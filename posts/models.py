import uuid
from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    CAT_CHOICES = [
        ("data", "Data"),
        ("ai", "AI"),
        ("dev", "Dev"),
        ("marketing", "Marketing"),
        ("realestate", "Real Estate"),
        ("finance", "Finance"),
        ("trend", "Trend"),
        ("etc", "기타"),
    ]
    key = models.CharField(max_length=50, choices=CAT_CHOICES, unique=True)
    label = models.CharField(max_length=50)
    order = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.label

    class Meta:
        ordering = ["order"]
        verbose_name = "카테고리"


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "태그"


def thumbnail_upload_path(instance, filename):
    ext = filename.rsplit(".", 1)[-1]
    return f"posts/thumbs/{uuid.uuid4().hex[:8]}.{ext}"


class Post(models.Model):
    KIND_CHOICES = [
        ("work", "포트폴리오"),
        ("post", "블로그"),
    ]
    GRAD_CHOICES = [
        ("pg-a", "그라디언트 A"),
        ("pg-b", "그라디언트 B"),
        ("pg-c", "그라디언트 C"),
        ("pg-d", "그라디언트 D"),
        ("pg-e", "그라디언트 E"),
    ]

    title = models.CharField(max_length=300)
    title_en = models.CharField(max_length=300, blank=True)
    slug = models.SlugField(max_length=300, unique=True, blank=True)
    excerpt = models.TextField(max_length=500, blank=True)
    content = models.TextField(blank=True)
    kind = models.CharField(max_length=10, choices=KIND_CHOICES, default="post")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="posts")
    tags = models.ManyToManyField(Tag, blank=True)
    thumbnail = models.ImageField(upload_to=thumbnail_upload_path, blank=True, null=True)
    grad = models.CharField(max_length=10, choices=GRAD_CHOICES, default="pg-a")
    featured = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)
    read_time = models.CharField(max_length=50, blank=True, help_text="예: 8 min, 프로젝트")
    github_url = models.URLField(blank=True)
    reference_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            base = self.title_en or self.title
            self.slug = slugify(base, allow_unicode=True)[:280]
            # 중복 방지
            if Post.objects.filter(slug=self.slug).exists():
                self.slug = f"{self.slug}-{uuid.uuid4().hex[:6]}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    def get_prev(self):
        return Post.objects.filter(is_published=True, created_at__lt=self.created_at).order_by("-created_at").first()

    def get_next(self):
        return Post.objects.filter(is_published=True, created_at__gt=self.created_at).order_by("created_at").first()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "포스트"


class PostAttachment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(upload_to="posts/attachments/")
    name = models.CharField(max_length=200, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name or str(self.file)
