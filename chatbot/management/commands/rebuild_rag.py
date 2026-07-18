"""
전체 사이트 정보를 ChatDocument로 재구축하는 관리 커맨드

사용법:
    python manage.py rebuild_rag
"""
from django.core.management.base import BaseCommand
from chatbot.models import ChatDocument
from posts.models import Post
from posts.rag_text import clean_for_rag
from core.models import Profile, Skill, Experience


class Command(BaseCommand):
    help = "전체 사이트 정보를 ChatDocument로 재구축합니다."

    def handle(self, *args, **options):
        created = updated = deleted = 0

        # ── 1. 프로필·역량·경력 ──────────────────────────────
        profile = Profile.objects.first()
        skills = Skill.objects.all()
        experiences = Experience.objects.filter(is_active=True).order_by("order")

        lines = ["=== 류호윤 프로필 ==="]
        if profile:
            if profile.name:
                lines.append(f"이름: {profile.name} ({profile.name_en or ''})")
            if profile.role:
                lines.append(f"역할/직함: {profile.role}")
            if profile.tagline:
                lines.append(f"한 줄 소개: {profile.tagline}")
            if profile.summary:
                lines.append(f"소개: {profile.summary}")
            if profile.bio:
                lines.append(f"상세 소개: {profile.bio}")
            if profile.email:
                lines.append(f"이메일: {profile.email}")
            if profile.location:
                lines.append(f"위치: {profile.location}")
            if profile.github_url:
                lines.append(f"GitHub: {profile.github_url}")
            if profile.linkedin_url:
                lines.append(f"LinkedIn: {profile.linkedin_url}")

        if skills:
            lines.append("\n=== 기술·역량 ===")
            for s in skills:
                note = f" — {s.note}" if s.note else ""
                lines.append(f"- {s.label} ({s.label_en}): {s.value}점{note}")

        if experiences:
            lines.append("\n=== 경력·학력 ===")
            for e in experiences:
                desc = f" | {e.description}" if e.description else ""
                lines.append(f"- [{e.get_exp_type_display()}] {e.year} {e.title}{desc}")

        _, was_created = ChatDocument.objects.update_or_create(
            source_ref="__profile__",
            defaults={
                "title": "류호윤 프로필 및 역량·경력",
                "content": "\n".join(lines),
                "category": "profile",
            },
        )
        if was_created:
            created += 1
        else:
            updated += 1
        self.stdout.write("  ✓ 프로필·역량·경력")

        # ── 2. 포스트 전체 ───────────────────────────────────
        published_slugs = set()
        for post in Post.objects.filter(is_published=True).select_related("category"):
            kind_label = "포트폴리오 프로젝트" if post.kind == "work" else "블로그 포스트"
            category_label = post.category.label if post.category else ""

            content_lines = [
                f"제목: {post.title}",
                f"종류: {kind_label}",
                f"카테고리: {category_label}",
            ]
            if post.excerpt:
                content_lines.append(f"요약: {post.excerpt}")
            content_lines.append("")
            content_lines.append(clean_for_rag(post.content))

            _, was_created = ChatDocument.objects.update_or_create(
                source_ref=post.slug,
                defaults={
                    "title": post.title,
                    "content": "\n".join(content_lines),
                    "category": "project" if post.kind == "work" else "post",
                },
            )
            published_slugs.add(post.slug)
            if was_created:
                created += 1
            else:
                updated += 1
            self.stdout.write(f"  ✓ 포스트: {post.title[:40]}")

        # ── 3. 삭제된 포스트의 ChatDocument 정리 ────────────
        for doc in ChatDocument.objects.exclude(source_ref__in=[*published_slugs, "__profile__"]):
            self.stdout.write(f"  ✗ 삭제: {doc.title[:40]}")
            doc.delete()
            deleted += 1

        self.stdout.write(self.style.SUCCESS(
            f"\n완료 — 생성 {created}개, 갱신 {updated}개, 삭제 {deleted}개"
            f"\n총 ChatDocument: {ChatDocument.objects.count()}개"
        ))
