from django.core.cache import cache
from django.test import TestCase, Client, override_settings
from django.contrib.auth.hashers import make_password

from .models import Document

LOCMEM = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}


@override_settings(CACHES=LOCMEM)
class ArchiveAccessSecurityTests(TestCase):
    """자료실 비밀번호 브루트포스 방어 회귀 테스트"""

    def setUp(self):
        cache.clear()  # rate limit 카운트 격리 (LocMem 전역 dict 공유 방지)
        self.doc = Document.objects.create(
            title="비밀 자료",
            file="archive/etc/secret.pdf",
            access_password=make_password("opensesame"),
        )
        self.url = f"/archive/{self.doc.pk}/access/"

    def test_wrong_password_shows_error(self):
        r = Client().post(self.url, {"code": "nope"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "접근 코드가 올바르지 않습니다")

    def test_password_attempts_ratelimited(self):
        """분당 10회 초과 시 rate limit 메시지 노출"""
        c = Client()
        last = None
        for _ in range(11):
            last = c.post(self.url, {"code": "nope"})
        self.assertContains(last, "시도가 너무 많습니다")
