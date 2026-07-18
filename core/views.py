from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import ensure_csrf_cookie
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme
from django_ratelimit.decorators import ratelimit
import json

from .models import Profile, Skill, SiteSetting, Experience, ContactMessage, MarqueeKeyword
from posts.models import Post, Category
from archive.models import Document
from chatbot.models import ChatLog


# ── 공개 페이지 ──────────────────────────────────────────

@ensure_csrf_cookie
def home(request):
    recent_posts = Post.objects.filter(is_published=True).select_related("category")[:5]
    keywords = list(MarqueeKeyword.objects.filter(is_active=True))
    # DB에 키워드 없으면 기본값 사용
    if not keywords:
        default = ["SQL", "GROWTH", "PYTHON", "GA4", "RAG", "TABLEAU", "DJANGO", "DATA STORY"]
        keywords = [MarqueeKeyword(text=t, is_highlight=(t in ("RAG", "GROWTH"))) for t in default]
    return render(request, "core/home.html", {"recent_posts": recent_posts, "keywords": keywords})


@ensure_csrf_cookie
def about(request):
    profile = Profile.objects.first()
    skills = list(Skill.objects.all())
    # 레이더(육각형) 차트용 데이터
    skills_json = [
        {"key": s.key, "label": s.label, "en": s.label_en, "value": s.value, "note": s.note}
        for s in skills
    ]
    experiences = Experience.objects.filter(is_active=True)
    # 섹션 헤더용 영문 kicker 라벨
    EXP_EN = {
        "education": "Education",
        "career": "Career",
        "certification": "Certification",
        "award": "Award",
        "activity": "Activity",
    }
    # 타입별 그룹핑
    exp_groups = {}
    for exp in experiences:
        key = exp.exp_type
        if key not in exp_groups:
            exp_groups[key] = {
                "label": exp.get_exp_type_display(),
                "label_en": EXP_EN.get(key, ""),
                "items": [],
            }
        exp_groups[key]["items"].append(exp)
    # 주요 프로젝트 (활동 아래에 표시)
    featured_posts = list(
        Post.objects.filter(kind="work", is_published=True)
        .select_related("category")
        .prefetch_related("tags")
        .order_by("-created_at")[:4]
    )
    return render(request, "core/about.html", {
        "skills": skills,
        "skills_json": skills_json,
        "exp_groups": exp_groups,
        "featured_posts": featured_posts,
    })


def colophon(request):
    return render(request, "core/colophon.html")


MAX_CONTACT_NAME_LEN = 100
MAX_CONTACT_EMAIL_LEN = 254
MAX_CONTACT_MESSAGE_LEN = 3000


@ratelimit(key="ip", rate="5/m", method="POST", block=False)
@ratelimit(key="ip", rate="20/h", method="POST", block=False)
def contact(request):
    sent = False
    if request.method == "POST":
        # 스팸 방어: IP 기준 5회/분·20회/시간 초과 시 차단
        if getattr(request, "limited", False):
            messages.error(request, "요청이 너무 많습니다. 잠시 후 다시 시도해주세요.")
            return render(request, "core/contact.html", {"sent": False})

        # 허니팟: 숨김 필드(website)가 채워져 있으면 봇으로 간주하고 조용히 성공 처리
        if request.POST.get("website"):
            return render(request, "core/contact.html", {"sent": True})

        name    = request.POST.get("name", "").strip()
        email   = request.POST.get("email", "").strip()
        message = request.POST.get("message", "").strip()

        if not (name and email and message):
            messages.error(request, "모든 항목을 입력해주세요.")
        elif (
            len(name) > MAX_CONTACT_NAME_LEN
            or len(email) > MAX_CONTACT_EMAIL_LEN
            or len(message) > MAX_CONTACT_MESSAGE_LEN
        ):
            messages.error(request, "입력이 너무 깁니다. 메시지는 3000자 이내로 작성해주세요.")
        else:
            # objects.create()는 EmailField 검증을 거치지 않으므로 직접 확인한다
            try:
                validate_email(email)
            except ValidationError:
                messages.error(request, "이메일 형식이 올바르지 않습니다.")
            else:
                ContactMessage.objects.create(name=name, email=email, message=message)
                sent = True
    return render(request, "core/contact.html", {"sent": sent})


# ── 인증 ──────────────────────────────────────────────

@ensure_csrf_cookie
@ratelimit(key="ip", rate="5/m", method="POST", block=False)
@ratelimit(key="post:username", rate="5/m", method="POST", block=False)
def login_view(request):
    if request.user.is_authenticated:
        return redirect("core:admin_dashboard")
    if request.method == "POST":
        is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

        # 브루트포스 방어: IP·username 기준 분당 5회 초과 시 차단
        if getattr(request, "limited", False):
            msg = "로그인 시도가 너무 많습니다. 잠시 후 다시 시도해주세요."
            if is_ajax:
                return JsonResponse({"ok": False, "error": msg}, status=429)
            messages.error(request, msg)
            return render(request, "core/login.html")

        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            if is_ajax:
                return JsonResponse({"ok": True})
            # 오픈 리다이렉트 방어: 자기 호스트 내부 경로만 허용
            next_url = request.GET.get("next", "")
            if next_url and url_has_allowed_host_and_scheme(
                next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
            ):
                return redirect(next_url)
            return redirect("core:admin_dashboard")
        if is_ajax:
            return JsonResponse({"ok": False, "error": "아이디 또는 비밀번호가 올바르지 않습니다."}, status=401)
        messages.error(request, "아이디 또는 비밀번호가 올바르지 않습니다.")
    return render(request, "core/login.html")


@require_POST
def logout_view(request):
    logout(request)
    return redirect("core:home")


# ── 관리자 대시보드 ────────────────────────────────────

@login_required
def admin_dashboard(request):
    context = {
        "post_count": Post.objects.count(),
        "work_count": Post.objects.filter(kind="work").count(),
        "blog_count": Post.objects.filter(kind="post").count(),
        "doc_count": Document.objects.count(),
        "chat_count": ChatLog.objects.count(),
        "msg_count": ContactMessage.objects.count(),
        "unread_count": ContactMessage.objects.filter(is_read=False).count(),
        "recent_posts": Post.objects.order_by("-created_at")[:5],
        "recent_chats": ChatLog.objects.order_by("-created_at")[:5],
        "recent_messages": ContactMessage.objects.order_by("-created_at")[:5],
    }
    return render(request, "core/admin_dashboard.html", context)


# ── 프로필 편집 ────────────────────────────────────────

@login_required
def profile_edit(request):
    """프로필 기본 정보 편집"""
    profile = Profile.objects.first()
    if not profile:
        profile = Profile.objects.create(name="이름을 입력하세요")

    if request.method == "POST":
        profile.name = request.POST.get("name", profile.name).strip()
        profile.name_en = request.POST.get("name_en", "").strip()
        profile.role = request.POST.get("role", "").strip()
        profile.tagline = request.POST.get("tagline", "").strip()
        profile.summary = request.POST.get("summary", "").strip()
        profile.bio = request.POST.get("bio", "").strip()
        profile.email = request.POST.get("email", "").strip()
        profile.location = request.POST.get("location", "").strip()
        profile.github_url = request.POST.get("github_url", "").strip()
        profile.linkedin_url = request.POST.get("linkedin_url", "").strip()
        # 상태 뱃지 (Open to work 등)
        profile.status_show = request.POST.get("status_show") == "on"
        profile.status_text_ko = request.POST.get("status_text_ko", "").strip()
        profile.status_text_en = request.POST.get("status_text_en", "").strip()
        profile.status_color = request.POST.get("status_color", "").strip() or "#3ddc84"
        if request.FILES.get("portrait"):
            profile.portrait = request.FILES["portrait"]
        profile.save()
        messages.success(request, "프로필이 저장되었습니다.")
        return redirect("core:profile_edit")

    return render(request, "core/profile_edit.html", {"profile": profile})


@login_required
def skills_edit(request):
    """역량 수치 편집"""
    skills = Skill.objects.all()

    if request.method == "POST":
        for skill in skills:
            val = request.POST.get(f"value_{skill.pk}", str(skill.value))
            note = request.POST.get(f"note_{skill.pk}", skill.note)
            try:
                skill.value = max(0, min(100, int(val)))
            except ValueError:
                pass
            skill.note = note.strip()
            skill.save()
        messages.success(request, "역량이 저장되었습니다.")
        return redirect("core:skills_edit")

    return render(request, "core/skills_edit.html", {"skills": skills})


@login_required
def experience_edit(request):
    """경력/학력 타임라인 편집"""
    experiences = Experience.objects.all()

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "add":
            Experience.objects.create(
                exp_type=request.POST.get("exp_type", "education"),
                year=request.POST.get("year", "").strip(),
                title=request.POST.get("title", "").strip(),
                description=request.POST.get("description", "").strip(),
                order=request.POST.get("order", 0),
            )
            messages.success(request, "항목이 추가되었습니다.")

        elif action == "delete":
            pk = request.POST.get("pk")
            Experience.objects.filter(pk=pk).delete()
            messages.success(request, "삭제되었습니다.")

        elif action == "edit":
            pk = request.POST.get("pk")
            exp = get_object_or_404(Experience, pk=pk)
            exp.exp_type = request.POST.get("exp_type", exp.exp_type)
            exp.year = request.POST.get("year", exp.year).strip()
            exp.title = request.POST.get("title", exp.title).strip()
            exp.description = request.POST.get("description", "").strip()
            exp.order = request.POST.get("order", exp.order)
            exp.is_active = request.POST.get("is_active") == "on"
            exp.save()
            messages.success(request, "수정되었습니다.")

        return redirect("core:experience_edit")

    return render(request, "core/experience_edit.html", {"experiences": experiences})
