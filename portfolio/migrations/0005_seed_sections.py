from django.db import migrations


SECTIONS = [
    ("education", "학력", "EDUCATION"),
    ("skills", "스킬", "SKILLS"),
    ("awards", "수상 · 자격증", "AWARDS & CERTIFICATES"),
    ("activities", "활동", "ACTIVITIES"),
    ("projects", "프로젝트", "PROJECTS"),
    ("languages", "어학", "LANGUAGE"),
    ("contact", "연락처", "CONTACT"),
]


def seed(apps, schema_editor):
    Section = apps.get_model("portfolio", "PortfolioSection")
    if Section.objects.exists():
        return
    for i, (kind, title, title_en) in enumerate(SECTIONS):
        Section.objects.create(
            kind=kind, title=title, title_en=title_en, order=i, is_visible=True
        )


def unseed(apps, schema_editor):
    apps.get_model("portfolio", "PortfolioSection").objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0004_portfoliosection"),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
