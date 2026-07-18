from django.core.cache import cache
from django.test import TestCase, Client, override_settings
from django.contrib.auth import get_user_model

LOCMEM = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}


@override_settings(CACHES=LOCMEM)
class LoginSecurityTests(TestCase):
    """로그인/로그아웃 보안 회귀 테스트 (rate limit·오픈 리다이렉트·메서드)"""

    def setUp(self):
        cache.clear()  # rate limit 카운트 격리 (LocMem 전역 dict 공유 방지)

    def test_login_bruteforce_ratelimited(self):
        """오답 로그인 5회 초과 시 429"""
        c = Client()
        statuses = [
            c.post(
                "/login/", {"username": "admin", "password": "wrong"},
                HTTP_X_REQUESTED_WITH="XMLHttpRequest",
            ).status_code
            for _ in range(7)
        ]
        self.assertEqual(statuses[:5], [401] * 5)
        self.assertIn(429, statuses[5:])

    def test_open_redirect_blocked(self):
        """next=//evil.com 은 무시하고 관리자 대시보드로 이동"""
        get_user_model().objects.create_user("admin", password="Str0ngPass!23")
        c = Client()
        r = c.post(
            "/login/?next=//evil.com",
            {"username": "admin", "password": "Str0ngPass!23"},
        )
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r.headers.get("Location"), "/admin-dashboard/")

    def test_open_redirect_allows_internal_path(self):
        """내부 경로 next 는 허용"""
        get_user_model().objects.create_user("admin", password="Str0ngPass!23")
        c = Client()
        r = c.post(
            "/login/?next=/posts/",
            {"username": "admin", "password": "Str0ngPass!23"},
        )
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r.headers.get("Location"), "/posts/")

    def test_logout_requires_post(self):
        """로그아웃은 GET 불가(405), POST만 허용"""
        self.assertEqual(Client().get("/logout/").status_code, 405)
        self.assertEqual(Client().post("/logout/").status_code, 302)
