from django.db import models


class ChatDocument(models.Model):
    """RAG 검색용 문서 조각"""
    CATEGORY_CHOICES = [
        ("profile", "프로필"),
        ("skill", "기술/역량"),
        ("post", "포스트"),
        ("project", "프로젝트"),
        ("etc", "기타"),
    ]
    title = models.CharField(max_length=255)
    content = models.TextField()
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default="etc")
    source_ref = models.CharField(max_length=255, blank=True, help_text="연결된 포스트 slug 등")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"[{self.category}] {self.title}"

    class Meta:
        verbose_name = "RAG 문서"


class ChatbotSetting(models.Model):
    """챗봇 위젯 설정 (단일 행)"""
    avatar = models.ImageField(upload_to="chatbot/", blank=True, null=True,
                               help_text="챗봇 헤더 아바타 이미지 (비우면 'HR' 이니셜)")
    header_title = models.CharField(max_length=60, blank=True, default="류호윤에게 물어보기")
    header_subtitle = models.CharField(max_length=80, blank=True, default="RAG · 포트폴리오 기반 답변")

    class Meta:
        verbose_name = "챗봇 설정"

    def __str__(self):
        return "챗봇 설정"

    @classmethod
    def load(cls):
        obj = cls.objects.first()
        if obj is None:
            obj = cls.objects.create()
        return obj


class ChatSession(models.Model):
    session_key = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.session_key


class ChatLog(models.Model):
    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name="logs", null=True, blank=True)
    question = models.TextField()
    answer = models.TextField()
    sources = models.TextField(blank=True, help_text="참조된 문서 제목 목록(JSON)")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} — {self.question[:40]}"

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "챗봇 대화 로그"
