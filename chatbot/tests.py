import json

from django.core.cache import cache
from django.test import TestCase, Client, override_settings

# rate limit이 DB 캐시 테이블에 의존하지 않도록 테스트에서는 LocMem 캐시 사용
LOCMEM = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}


@override_settings(CACHES=LOCMEM, OPENAI_API_KEY="")
class ChatApiSecurityTests(TestCase):
    """챗봇 API 보안 회귀 테스트 (CSRF·허니팟·길이·Origin)"""

    def setUp(self):
        cache.clear()  # rate limit 카운트 격리 (LocMem 전역 dict 공유 방지)
        self.client = Client(enforce_csrf_checks=True)
        self.url = "/chatbot/api/"

    def _csrf_token(self):
        # /chatbot/ 페이지는 @ensure_csrf_cookie로 csrftoken 쿠키를 세팅한다
        self.client.get("/chatbot/")
        return self.client.cookies["csrftoken"].value

    def test_csrf_required(self):
        """토큰 없는 POST는 CSRF 403"""
        r = self.client.post(self.url, data='{"question":"hi"}', content_type="application/json")
        self.assertEqual(r.status_code, 403)

    def test_chat_page_sets_csrf_cookie(self):
        r = self.client.get("/chatbot/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("csrftoken", r.cookies)

    def test_valid_request(self):
        """유효 토큰 + 빈 허니팟 → 200 (보안 계층 통과)"""
        token = self._csrf_token()
        r = self.client.post(
            self.url, data='{"question":"안녕하세요","website":""}',
            content_type="application/json", HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(r.status_code, 200)

    def test_honeypot_blocks_bot(self):
        """허니팟(website) 필드가 채워지면 400"""
        token = self._csrf_token()
        r = self.client.post(
            self.url, data='{"question":"hi","website":"http://spam"}',
            content_type="application/json", HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(r.status_code, 400)

    def test_question_length_cap(self):
        """300자 초과 질문은 400"""
        token = self._csrf_token()
        r = self.client.post(
            self.url, data=json.dumps({"question": "a" * 301, "website": ""}),
            content_type="application/json", HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(r.status_code, 400)

    def test_cross_origin_rejected(self):
        """다른 Origin에서 온 요청은 403"""
        token = self._csrf_token()
        r = self.client.post(
            self.url, data='{"question":"hi","website":""}',
            content_type="application/json", HTTP_X_CSRFTOKEN=token,
            HTTP_ORIGIN="https://evil.example.com",
        )
        self.assertEqual(r.status_code, 403)


@override_settings(CACHES=LOCMEM, OPENAI_API_KEY="", CHATBOT_DAILY_CAP=3, RATELIMIT_ENABLE=False)
class ChatDailyCapTests(TestCase):
    """챗봇 비용 서킷 브레이커(전역 일일 호출 상한) 회귀 테스트

    IP 레이트리밋(5/분·20/시간)과 무관하게 '일일 전역 카운터'만 검증하기 위해
    RATELIMIT_ENABLE=False로 데코레이터를 끈다. (IP 리밋은 ChatApiSecurityTests가
    아닌 별개 계층으로, 여기서는 서킷 브레이커 로직에만 집중한다.)
    """

    def setUp(self):
        cache.clear()  # 일일 카운터 격리
        self.client = Client(enforce_csrf_checks=True)
        self.url = "/chatbot/api/"

    def _csrf_token(self):
        self.client.get("/chatbot/")
        return self.client.cookies["csrftoken"].value

    def _ask(self, token, q="안녕하세요"):
        return self.client.post(
            self.url, data=json.dumps({"question": q, "website": ""}),
            content_type="application/json", HTTP_X_CSRFTOKEN=token,
        )

    def test_requests_within_cap_pass(self):
        """상한(3) 이내 요청은 통과(200)"""
        token = self._csrf_token()
        for _ in range(3):
            self.assertEqual(self._ask(token).status_code, 200)

    def test_request_over_cap_blocked_with_429(self):
        """상한 초과 요청은 OpenAI 호출 없이 429로 차단"""
        token = self._csrf_token()
        for _ in range(3):
            self.assertEqual(self._ask(token).status_code, 200)
        r = self._ask(token)  # 4번째 — 상한 초과
        self.assertEqual(r.status_code, 429)
        self.assertIn("error", r.json())

    def test_blocked_request_is_not_logged(self):
        """상한 초과로 차단된 요청은 대화 로그를 남기지 않는다(호출 자체를 건너뜀)"""
        from chatbot.models import ChatLog
        token = self._csrf_token()
        for _ in range(3):
            self._ask(token)
        self.assertEqual(ChatLog.objects.count(), 3)
        self._ask(token)  # 차단됨
        self.assertEqual(ChatLog.objects.count(), 3)

    def test_invalid_requests_do_not_consume_cap(self):
        """유효성 검증 실패(허니팟 등) 요청은 일일 카운터를 소모하지 않는다"""
        token = self._csrf_token()
        # 허니팟에 걸리는 봇 요청 5회 — 카운터를 소모하면 안 됨
        for _ in range(5):
            self.client.post(
                self.url, data='{"question":"hi","website":"http://spam"}',
                content_type="application/json", HTTP_X_CSRFTOKEN=token,
            )
        # 이후 정상 요청 3회는 여전히 상한 이내라 모두 통과해야 함
        for _ in range(3):
            self.assertEqual(self._ask(token).status_code, 200)

    @override_settings(CHATBOT_DAILY_CAP=0)
    def test_cap_disabled_allows_all(self):
        """상한 0이면 비활성 — 다수 요청도 모두 통과"""
        token = self._csrf_token()
        for _ in range(10):
            self.assertEqual(self._ask(token).status_code, 200)


class RagSearchTests(TestCase):
    """RAG 검색(_simple_rag_search) — 동의어 확장·프로필 상시 포함·폴백"""

    def setUp(self):
        from chatbot.models import ChatDocument
        ChatDocument.objects.create(
            source_ref="__profile__", category="profile",
            title="류호윤 프로필 및 역량·경력",
            content=("=== 류호윤 프로필 ===\n이름: 류호윤\n"
                     "이메일: test@example.com\n"
                     "GitHub: https://github.com/test\n"
                     "LinkedIn: https://linkedin.com/in/test\n"),
        )
        ChatDocument.objects.create(
            source_ref="proj-1", category="project",
            title="청약 인사이트 대시보드",
            content="제목: 청약 인사이트 대시보드\n청약 데이터 분석 프로젝트",
        )

    def _titles(self, q):
        from chatbot.views import _simple_rag_search
        return [d.title for d in _simple_rag_search(q)]

    def test_email_synonyms_find_profile(self):
        """'메일'·'이메일'·'연락처' 등 변형이 모두 프로필 문서를 찾는다"""
        for q in ["이메일 알려줘", "메일 뭐야", "연락처 어떻게 돼", "email?"]:
            self.assertIn("류호윤 프로필 및 역량·경력", self._titles(q), msg=q)

    def test_github_linkedin_synonyms(self):
        """'깃헙'·'깃허브'·'링크드인'도 프로필을 찾는다"""
        for q in ["깃헙 주소", "깃허브 링크", "링크드인 있어?"]:
            self.assertIn("류호윤 프로필 및 역량·경력", self._titles(q), msg=q)

    def test_profile_always_included(self):
        """프로젝트 질문에도 프로필 문서가 함께 포함된다"""
        self.assertIn("류호윤 프로필 및 역량·경력", self._titles("청약 대시보드 알려줘"))

    def test_no_match_falls_back_to_profile_only(self):
        """매칭 없는 질문은 아무 문서나 나열하지 않고 프로필만 반환"""
        from chatbot.views import _simple_rag_search
        docs = _simple_rag_search("zzzz 존재하지않는단어")
        self.assertEqual([d.source_ref for d in docs], ["__profile__"])


class RagTextCleanTests(TestCase):
    """clean_for_rag — SVG·HTML·코드펜스 제거"""

    def test_svg_removed(self):
        from posts.rag_text import clean_for_rag
        raw = '본문 시작\n<svg width="10"><path d="M0 0L9 9"/></svg>\n본문 끝'
        out = clean_for_rag(raw)
        self.assertNotIn("<svg", out)
        self.assertNotIn("<path", out)
        self.assertIn("본문 시작", out)
        self.assertIn("본문 끝", out)

    def test_image_keeps_alt(self):
        from posts.rag_text import clean_for_rag
        self.assertIn("대체텍스트", clean_for_rag("![대체텍스트](https://x/y.png)"))

    def test_limit_applied(self):
        from posts.rag_text import clean_for_rag
        self.assertLessEqual(len(clean_for_rag("가" * 5000, limit=100)), 100)


