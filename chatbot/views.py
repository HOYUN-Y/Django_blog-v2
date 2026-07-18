import json
import logging
import os
from urllib.parse import urlparse
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils import timezone
from django.conf import settings
from django.core.cache import cache
from django_ratelimit.decorators import ratelimit

from .models import ChatDocument, ChatLog, ChatSession, ChatbotSetting

logger = logging.getLogger(__name__)


def _get_or_create_session(request):
    key = request.session.session_key
    if not key:
        request.session.create()
        key = request.session.session_key
    session, _ = ChatSession.objects.get_or_create(session_key=key)
    return session


def _simple_rag_search(question, top_k=5):
    """키워드 기반 검색 + 매칭 키워드 수 기준 관련도 정렬.

    - 동의어 확장: 사용자가 다양하게 부르는 말(메일·깃헙 등)을 실제 문서 표기로 보정
    - 프로필 문서 상시 포함: 연락처·소개·역량 질문은 프로필 문서에 답이 있으므로,
      결과에 프로필 문서(__profile__)를 항상 포함해 검색어 변형에도 답할 수 있게 한다
    - 폴백: 매칭이 없어도 최소한 프로필 문서를 우선 제공(엉뚱한 문서 나열 방지)
    """
    from django.db.models import Q

    # 한국어는 대소문자 구분 없음; 1글자 조사 등 제외
    words = [w for w in question.split() if len(w) > 1]

    # ── 동의어 확장 ── 사용자 표현 → 문서에 실제로 쓰인 표기(들)
    SYNONYMS = {
        "메일": ["이메일"], "이메일": ["이메일"], "email": ["이메일"], "mail": ["이메일"],
        "연락": ["이메일", "연락"], "연락처": ["이메일"], "contact": ["이메일"],
        "깃헙": ["github"], "깃허브": ["github"], "깃": ["github"], "git": ["github"],
        "링크드인": ["linkedin"], "링크드": ["linkedin"],
        "주소": ["이메일", "github", "linkedin", "위치"], "위치": ["위치"],
        "이력": ["경력", "학력"], "경력": ["경력"], "학력": ["학력"],
        "자격증": ["자격증"], "수상": ["수상"], "스킬": ["역량"], "기술": ["역량", "기술"],
    }
    expanded = set(words)
    ql = question.lower()
    for key, vals in SYNONYMS.items():
        if key in ql:
            expanded.update(vals)

    search_terms = [w for w in expanded if len(w) > 1]

    q = Q()
    for term in search_terms:
        q |= Q(title__icontains=term) | Q(content__icontains=term)

    candidates = list(ChatDocument.objects.filter(q)) if search_terms else []

    # 프로필 문서는 연락처·소개·역량의 단일 출처 → 항상 후보에 포함(중복 제거)
    profile_doc = ChatDocument.objects.filter(source_ref="__profile__").first()
    if profile_doc and profile_doc.pk not in {d.pk for d in candidates}:
        candidates.append(profile_doc)

    if not candidates:
        # 매칭·프로필 둘 다 없을 때만 전체 폴백
        return list(ChatDocument.objects.all()[:top_k])

    # 매칭 키워드 수로 점수 계산 (많이 포함될수록 앞으로). 프로필은 약한 가산점으로
    # 동점 시 우선하되, 명확히 매칭된 문서가 있으면 그 뒤로 밀린다.
    def relevance(doc):
        haystack = (doc.title + " " + doc.content).lower()
        score = sum(1 for w in search_terms if w.lower() in haystack)
        if doc.source_ref == "__profile__":
            score += 0.5
        return score

    candidates.sort(key=relevance, reverse=True)
    return candidates[:top_k]


def _call_openai(question, context_docs):
    """OpenAI API를 사용한 RAG 답변 생성"""
    try:
        from openai import OpenAI
        client = OpenAI(api_key=settings.OPENAI_API_KEY)

        # 프로필 문서는 연락처·역량·경력이 한 곳에 모여 있어 뒤쪽이 잘리면
        # 이메일·GitHub 등을 놓친다 → 프로필은 넉넉히(1600자), 나머지는 600자.
        def _clip(d):
            limit = 1600 if d.source_ref == "__profile__" else 600
            return f"[{d.title}]\n{d.content[:limit]}"

        context = "\n\n".join(_clip(d) for d in context_docs)

        system_prompt = (
            "당신은 류호윤(Hoyun Ryu)의 개인 포트폴리오 사이트 어시스턴트입니다.\n\n"
            "## 절대 원칙 (반드시 준수)\n"
            "1. 아래 [관련 정보]에 명시된 내용만 근거로 답변합니다.\n"
            "2. [관련 정보]에 없는 내용은 절대 추측하거나 지어내지 않습니다.\n"
            "3. 정보가 없으면 '해당 정보는 현재 등록되어 있지 않습니다. 직접 문의해 주세요.'라고 답합니다.\n"
            "4. 류호윤이 하지 않은 프로젝트, 갖지 않은 경력, 말하지 않은 의견을 만들어내지 않습니다.\n"
            "5. 불확실한 경우 '정확한 정보를 위해 직접 문의해 주세요.'라고 안내합니다.\n\n"
            "## 답변 방식\n"
            "- 한국어로 작성, 친절하고 간결하게 (3~5문장)\n"
            "- 프로젝트/포스트 목록 질문 시 [관련 정보]에 있는 항목만 나열\n"
            "- 수치(점수, 날짜, 수상 등)는 [관련 정보]에 명시된 것만 사용\n"
        )

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"관련 정보:\n{context}\n\n질문: {question}"},
            ],
            max_tokens=500,
            temperature=0.7,
        )
        return response.choices[0].message.content.strip()
    except Exception:
        logger.exception("OpenAI 답변 생성 실패")
        return "현재 답변 생성에 오류가 발생했습니다. 잠시 후 다시 시도해주세요."


MAX_QUESTION_LEN = 300


def _daily_openai_cap_reached():
    """사이트 전체의 하루 OpenAI 호출 상한 도달 여부를 반환한다.

    IP 레이트리밋은 IP당 방어라 IP를 바꿔가며 호출하는 분산 트래픽의 과금을 막지
    못한다. 이 함수는 IP와 무관한 전역 일일 카운터로 총 호출량에 상한을 건다.

    상한(settings.CHATBOT_DAILY_CAP)이 0 이하이면 비활성(항상 False). 그 외에는
    호출 시도마다 오늘 날짜(Asia/Seoul) 카운터를 1 증가시키고, 상한을 넘었으면
    True를 반환해 실제 OpenAI 호출을 차단한다. 카운터는 캐시에 48시간 TTL로
    저장돼 자정이 지나면 자연히 새 날짜 키로 리셋된다.
    """
    cap = getattr(settings, "CHATBOT_DAILY_CAP", 0)
    if cap <= 0:
        return False  # 비활성

    key = "chatbot:openai_calls:" + timezone.localdate().strftime("%Y%m%d")
    # incr는 키가 없으면 ValueError를 던지므로 add로 먼저 0을 만든 뒤 증가시킨다.
    cache.add(key, 0, 60 * 60 * 48)
    try:
        current = cache.incr(key)
    except ValueError:
        # add와 incr 사이에 키가 만료된 극단적 경쟁 상황 — 1로 재생성한다.
        cache.add(key, 1, 60 * 60 * 48)
        current = 1
    return current > cap


@login_required
def chatbot_admin(request):
    """관리자 챗봇 탭 — 아바타·헤더 설정 + 대화 로그 열람"""
    cfg = ChatbotSetting.load()

    if request.method == "POST":
        cfg.header_title = request.POST.get("header_title", "").strip() or cfg.header_title
        cfg.header_subtitle = request.POST.get("header_subtitle", "").strip()
        if request.POST.get("clear_avatar") == "on" and cfg.avatar:
            cfg.avatar.delete(save=False)
            cfg.avatar = None
        new_avatar = request.FILES.get("avatar")
        if new_avatar:
            if new_avatar.content_type not in {"image/jpeg", "image/png", "image/webp", "image/gif"}:
                messages.error(request, "이미지 파일(JPG·PNG·WEBP·GIF)만 업로드할 수 있습니다.")
                return redirect("chatbot:manage")
            if new_avatar.size > 4 * 1024 * 1024:
                messages.error(request, "4MB 이하 이미지만 업로드할 수 있습니다.")
                return redirect("chatbot:manage")
            cfg.avatar = new_avatar
        cfg.save()
        messages.success(request, "챗봇 설정이 저장되었습니다.")
        return redirect("chatbot:manage")

    logs = ChatLog.objects.select_related("session")  # Meta.ordering = -created_at
    total = logs.count()
    today = logs.filter(created_at__date=timezone.localdate()).count()
    paginator = Paginator(logs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))
    for lg in page_obj:
        try:
            lg.source_list = json.loads(lg.sources) if lg.sources else []
        except (ValueError, TypeError):
            lg.source_list = []

    return render(request, "chatbot/manage.html", {
        "cfg": cfg,
        "page_obj": page_obj,
        "total": total,
        "today": today,
    })


@ensure_csrf_cookie
def chat_page(request):
    """모바일 전용 챗봇 전체 페이지 (오버레이 대신 별도 화면으로 열람).
    ensure_csrf_cookie로 진입 시 csrftoken 쿠키를 보장해 이후 API 호출의 CSRF 검증을 통과시킨다."""
    return render(request, "chatbot/page.html")


def _origin_allowed(request):
    """요청 Origin/Referer가 자기 도메인(또는 ALLOWED_HOSTS)에서 온 것인지 검증.
    로컬(HTTP)에서는 Django CSRF의 Origin 검사가 동작하지 않으므로 명시적 방어를 더한다."""
    origin = request.META.get("HTTP_ORIGIN") or request.META.get("HTTP_REFERER", "")
    if not origin:
        return True  # Origin 헤더 없는 정상 클라이언트 허용 (CSRF 토큰이 2차 방어)
    host = urlparse(origin).netloc.split(":")[0]
    if host == request.get_host().split(":")[0]:
        return True
    for h in settings.ALLOWED_HOSTS:
        if h in ("*", ""):
            continue
        allowed = h.lstrip(".")
        if host == allowed or host.endswith("." + allowed):
            return True
    return False


@require_POST
@ratelimit(key='ip', rate='5/m', block=False)
@ratelimit(key='ip', rate='20/h', block=False)
def chat_api(request):
    if getattr(request, 'limited', False):
        return JsonResponse(
            {"error": "요청이 너무 많습니다. 잠시 후 다시 시도해주세요."},
            status=429,
        )

    if not _origin_allowed(request):
        return JsonResponse({"error": "허용되지 않은 요청입니다."}, status=403)

    try:
        data = json.loads(request.body)
        question = data.get("question", "").strip()
    except (json.JSONDecodeError, KeyError):
        return JsonResponse({"error": "잘못된 요청입니다."}, status=400)

    # 허니팟: 숨김 필드(website)가 채워져 있으면 봇으로 간주
    if data.get("website"):
        return JsonResponse({"error": "잘못된 요청입니다."}, status=400)

    if len(question) > MAX_QUESTION_LEN:
        return JsonResponse({"error": "질문이 너무 깁니다."}, status=400)

    if not question:
        return JsonResponse({"error": "질문을 입력해주세요."}, status=400)

    # 비용 서킷 브레이커: 사이트 전체 하루 OpenAI 호출 상한 초과 시 차단.
    # 유효성 검증을 모두 통과한 요청만 카운트한다(봇/오류 요청은 카운터를 소모하지 않음).
    if _daily_openai_cap_reached():
        logger.warning("챗봇 일일 호출 상한 도달 — OpenAI 호출을 차단했습니다.")
        return JsonResponse(
            {"error": "오늘 대화 이용량이 많아 잠시 답변이 제한됩니다. 내일 다시 이용해 주세요."},
            status=429,
        )

    docs = _simple_rag_search(question)

    if settings.OPENAI_API_KEY:
        answer = _call_openai(question, docs)
    else:
        answer = "OpenAI API 키가 설정되지 않아 답변을 생성할 수 없습니다."

    session = _get_or_create_session(request)
    source_titles = [d.title for d in docs]
    ChatLog.objects.create(
        session=session,
        question=question,
        answer=answer,
        sources=json.dumps(source_titles, ensure_ascii=False),
    )

    return JsonResponse({"answer": answer, "sources": source_titles})
