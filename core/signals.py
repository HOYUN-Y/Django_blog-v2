from django.db.models.signals import post_save
from django.dispatch import receiver


def _update_profile_document():
    """프로필·역량·경력을 하나의 ChatDocument로 통합 갱신"""
    try:
        from chatbot.models import ChatDocument
        from core.models import Profile, Skill, Experience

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

        content = "\n".join(lines)

        ChatDocument.objects.update_or_create(
            source_ref="__profile__",
            defaults={
                "title": "류호윤 프로필 및 역량·경력",
                "content": content,
                "category": "profile",
            },
        )
    except Exception as e:
        print(f"[signals] 프로필 ChatDocument 동기화 실패: {e}")


@receiver(post_save, sender='core.Profile')
def sync_profile(sender, instance, **kwargs):
    _update_profile_document()


@receiver(post_save, sender='core.Skill')
def sync_skill(sender, instance, **kwargs):
    _update_profile_document()


@receiver(post_save, sender='core.Experience')
def sync_experience(sender, instance, **kwargs):
    _update_profile_document()
