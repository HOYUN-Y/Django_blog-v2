import uuid

from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class PortfolioSettings(models.Model):
    """포트폴리오 페이지 전역 설정 (싱글턴, id=1).

    이름·사진·이메일·GitHub·위치 등 신원 정보는 core.Profile을 재사용하고,
    여기에는 포트폴리오 페이지 전용 필드만 둔다.
    """
    is_public = models.BooleanField(
        default=True, help_text="공개 여부 (끄면 로그인한 관리자만 열람)"
    )
    year_label = models.CharField(
        max_length=20, default="2026", help_text="헤더 라벨 (예: PORTFOLIO — 2026)"
    )
    headline_typing = models.CharField(
        max_length=100, blank=True, default="경영과 기술을 잇는",
        help_text="히어로에서 타이핑되는 한 줄 (커서와 함께 표시)"
    )
    intro = models.TextField(
        blank=True, help_text="히어로 소개문 (여러 줄 가능)"
    )
    hero_tags = models.CharField(
        max_length=300, blank=True,
        help_text="히어로 태그 칩 (쉼표로 구분, 예: 경영학 × 컴퓨터공학, 데이터 분석, 서비스 기획)"
    )
    contact_headline = models.CharField(
        max_length=100, blank=True, default="함께 이야기해요",
        help_text="연락처 섹션 큰 제목"
    )
    contact_sub = models.CharField(
        max_length=200, blank=True,
        help_text="연락처 섹션 부제 (예: 데이터로 비즈니스 문제를 푸는 사람, 류호윤입니다.)"
    )
    born = models.CharField(
        max_length=40, blank=True, help_text="생년월일 (예: 1990. 01. 01)"
    )
    blog_url = models.CharField(
        max_length=300, blank=True, help_text="Blog 버튼 링크 (비우면 홈으로)"
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return "포트폴리오 설정"

    @property
    def hero_tag_list(self):
        return [t.strip() for t in self.hero_tags.split(",") if t.strip()]

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    class Meta:
        verbose_name = "포트폴리오 설정"


class PortfolioSection(models.Model):
    """포트폴리오 페이지의 섹션(순서·표시·커스텀)을 어드민에서 구성.

    고정 타입(학력·스킬 등)은 해당 항목 모델을 끌어와 렌더하고,
    custom 타입은 제목 + 마크다운 본문을 렌더한다.
    """
    KIND_CHOICES = [
        ("education", "학력"),
        ("skills", "스킬"),
        ("awards", "수상 · 자격증"),
        ("activities", "활동"),
        ("projects", "프로젝트"),
        ("languages", "어학"),
        ("contact", "연락처"),
        ("custom", "커스텀"),
    ]
    kind = models.CharField(max_length=20, choices=KIND_CHOICES, default="custom")
    title = models.CharField(max_length=80, help_text="섹션 제목 (내비·헤더 라벨)")
    title_en = models.CharField(max_length=80, blank=True, help_text="영문 라벨 (헤더 우측)")
    body = models.TextField(blank=True, help_text="커스텀 섹션 본문 (Markdown)")
    order = models.PositiveIntegerField(default=0, help_text="작을수록 위")
    is_visible = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.order}. {self.title} ({self.get_kind_display()})"

    @property
    def is_fixed(self):
        return self.kind != "custom"

    @property
    def anchor(self):
        return self.kind if self.is_fixed else f"custom-{self.pk}"

    class Meta:
        ordering = ["order", "pk"]
        verbose_name = "포트폴리오 섹션"


class PortfolioEducation(models.Model):
    """01 학력"""
    period = models.CharField(max_length=40, help_text="예: 2016 — 2025")
    org = models.CharField(max_length=200, help_text="학교/기관명")
    degree = models.CharField(max_length=40, blank=True, help_text="예: 학사")
    detail = models.CharField(max_length=300, blank=True, help_text="전공·위치 등")
    badge = models.CharField(max_length=60, blank=True, help_text="예: GPA 4.0 / 4.5")
    order = models.PositiveIntegerField(default=0, help_text="작을수록 위")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.period} {self.org}"

    class Meta:
        ordering = ["order"]
        verbose_name = "학력"


class PortfolioSkillBar(models.Model):
    """02 스킬 — 막대 그래프"""
    group = models.CharField(max_length=60, help_text="그룹명 (예: 데이터 · 분석)")
    name = models.CharField(max_length=100, help_text="스킬명")
    value = models.PositiveIntegerField(default=70, help_text="0~100")
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} ({self.value})"

    class Meta:
        ordering = ["order"]
        verbose_name = "스킬 (막대)"


class PortfolioSkillTag(models.Model):
    """02 스킬 — 태그 pill"""
    group = models.CharField(max_length=60, help_text="그룹명 (예: 개발 · 도구)")
    name = models.CharField(max_length=60)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"[{self.group}] {self.name}"

    class Meta:
        ordering = ["order"]
        verbose_name = "스킬 (태그)"


class PortfolioAward(models.Model):
    """03 수상 · 자격증"""
    icon = models.CharField(max_length=8, blank=True, default="🏆", help_text="이모지 아이콘")
    title = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=400, blank=True)
    date = models.CharField(max_length=20, blank=True, help_text="예: 2023.07")
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title

    class Meta:
        ordering = ["order"]
        verbose_name = "수상 · 자격증"


class PortfolioActivity(models.Model):
    """04 활동"""
    period = models.CharField(max_length=40, blank=True, help_text="예: 2023")
    title = models.CharField(max_length=200)
    detail = models.CharField(max_length=400, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title

    class Meta:
        ordering = ["order"]
        verbose_name = "활동"


class PortfolioProject(models.Model):
    """05 프로젝트"""
    context = models.CharField(max_length=100, blank=True, help_text="예: 캡스톤디자인 · A")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, help_text="카드·상세 상단 요약")
    tags = models.CharField(max_length=200, blank=True, help_text="쉼표 구분 (예: Python, LightGBM)")
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    # ── 상세 페이지 ──
    slug = models.SlugField(max_length=200, unique=True, blank=True, allow_unicode=True)
    subtitle = models.CharField(max_length=200, blank=True, help_text="상세 상단 한 줄 부제")
    role = models.CharField(max_length=100, blank=True, help_text="예: 1인 개발 · 데이터 분석")
    period = models.CharField(max_length=60, blank=True, help_text="예: 2023.03 — 2023.06")
    cover = models.ImageField(upload_to="portfolio/", blank=True, null=True, help_text="상세 커버 이미지")
    github_url = models.URLField(blank=True)
    demo_url = models.URLField(blank=True, help_text="데모/참고 링크")
    body = models.TextField(blank=True, help_text="상세 본문 (Markdown · 다이어그램·코드·표 지원)")

    def __str__(self):
        return self.title

    @property
    def tag_list(self):
        return [t.strip() for t in self.tags.split(",") if t.strip()]

    @property
    def has_detail(self):
        return bool(self.body.strip())

    def get_absolute_url(self):
        return reverse("portfolio:project_detail", args=[self.slug])

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title, allow_unicode=True)[:180] or "project"
            self.slug = base
            if PortfolioProject.objects.filter(slug=self.slug).exclude(pk=self.pk).exists():
                self.slug = f"{base}-{uuid.uuid4().hex[:6]}"
        super().save(*args, **kwargs)

    class Meta:
        ordering = ["order"]
        verbose_name = "프로젝트"


class PortfolioLanguage(models.Model):
    """06 어학"""
    name = models.CharField(max_length=100, help_text="예: TOEIC, OPIc")
    score = models.CharField(max_length=100, blank=True, help_text="예: 900 / AL")
    date = models.CharField(max_length=20, blank=True, help_text="예: 2023.05")
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} {self.score}"

    class Meta:
        ordering = ["order"]
        verbose_name = "어학"
