from django.db import models


class Profile(models.Model):
    name = models.CharField(max_length=100)
    name_en = models.CharField(max_length=100, blank=True)
    role = models.CharField(max_length=200, blank=True)
    tagline = models.CharField(max_length=300, blank=True)
    summary = models.TextField(blank=True)
    bio = models.TextField(blank=True, help_text="소개 페이지용 상세 소개문")
    email = models.EmailField(blank=True)
    location = models.CharField(max_length=100, blank=True)
    github_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    portrait = models.ImageField(upload_to="profile/", blank=True, null=True)
    # 상태 뱃지 (Open to work 등) — 프로필 편집에서 문구·색상 지정
    status_show = models.BooleanField(default=True, help_text="상태 뱃지 표시 여부")
    status_text_ko = models.CharField(max_length=50, blank=True, default="취업 준비 중", help_text="상태 뱃지 한글 문구")
    status_text_en = models.CharField(max_length=50, blank=True, default="Open to work", help_text="상태 뱃지 영문 문구")
    status_color = models.CharField(max_length=20, blank=True, default="#3ddc84", help_text="상태 표시등 색상 (hex, 예: #3ddc84)")
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "프로필"


class Skill(models.Model):
    SKILL_KEYS = [
        ("data", "데이터"),
        ("ai", "인공지능"),
        ("dev", "개발"),
        ("realestate", "부동산"),
        ("finance", "금융"),
        ("marketing", "마케팅"),
    ]
    key = models.CharField(max_length=50, choices=SKILL_KEYS, unique=True)
    label = models.CharField(max_length=50)
    label_en = models.CharField(max_length=50, blank=True)
    value = models.IntegerField(default=50, help_text="0~100")
    note = models.CharField(max_length=200, blank=True)
    order = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.label} ({self.value})"

    class Meta:
        ordering = ["order"]
        verbose_name = "역량"


class Experience(models.Model):
    """학력/경력/자격증 타임라인 항목"""
    TYPE_CHOICES = [
        ("education", "학력"),
        ("career", "경력"),
        ("certification", "자격증"),
        ("award", "수상"),
        ("activity", "활동"),
    ]
    exp_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="education")
    year = models.CharField(max_length=20, help_text="예: 2024, 2022-2024")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"[{self.get_exp_type_display()}] {self.year} {self.title}"

    class Meta:
        ordering = ["exp_type", "order", "-year"]
        verbose_name = "경험/학력/경력"


class ContactMessage(models.Model):
    """방문자 문의 메시지"""
    name = models.CharField(max_length=100)
    email = models.EmailField()
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.email}) — {self.created_at:%Y-%m-%d %H:%M}"

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "문의 메시지"


class MarqueeKeyword(models.Model):
    text = models.CharField(max_length=50, help_text="표시할 키워드 (예: PYTHON, RAG)")
    is_highlight = models.BooleanField(default=False, help_text="주황색 강조 여부")
    order = models.PositiveIntegerField(default=0, help_text="작을수록 앞에 표시")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.text

    class Meta:
        ordering = ["order"]
        verbose_name = "홈 키워드 (마퀴)"


class SiteSetting(models.Model):
    key = models.CharField(max_length=100, unique=True)
    value = models.TextField(blank=True)
    description = models.CharField(max_length=300, blank=True)

    def __str__(self):
        return self.key

    class Meta:
        verbose_name = "사이트 설정"
