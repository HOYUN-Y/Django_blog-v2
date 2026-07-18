import uuid
import os
from django.db import models


def document_upload_path(instance, filename):
    ext = filename.rsplit(".", 1)[-1]
    safe = uuid.uuid4().hex[:10]
    return f"archive/{instance.doc_type}/{safe}.{ext}"


class Document(models.Model):
    DOC_TYPE_CHOICES = [
        ("resume", "이력서/CV"),
        ("certification", "자격증/성적표"),
        ("project", "프로젝트"),
        ("etc", "기타"),
    ]

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    doc_type = models.CharField(max_length=50, choices=DOC_TYPE_CHOICES, default="etc")
    file = models.FileField(upload_to=document_upload_path)
    original_filename = models.CharField(max_length=255, blank=True)
    access_password = models.CharField(max_length=128, blank=True, help_text="비워두면 비밀번호 없이 열람 가능")
    allow_download = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.file and not self.original_filename:
            self.original_filename = os.path.basename(self.file.name)
        super().save(*args, **kwargs)

    def get_extension(self):
        if self.original_filename:
            return self.original_filename.rsplit(".", 1)[-1].upper()
        return ""

    def __str__(self):
        return self.title

    class Meta:
        ordering = ["order", "-uploaded_at"]
        verbose_name = "자료"
