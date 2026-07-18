from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import Http404
from collections import OrderedDict
import markdown

from core.models import Profile
from .models import (
    PortfolioSettings,
    PortfolioSection,
    PortfolioEducation,
    PortfolioSkillBar,
    PortfolioSkillTag,
    PortfolioAward,
    PortfolioActivity,
    PortfolioProject,
    PortfolioLanguage,
)


def _md(text):
    return markdown.markdown(
        text or "", extensions=["extra", "codehilite", "toc", "fenced_code"]
    )


def _grouped(qs, key="group"):
    """group 필드 기준으로 순서를 보존해 묶는다."""
    out = OrderedDict()
    for obj in qs:
        out.setdefault(getattr(obj, key), []).append(obj)
    return list(out.items())


def portfolio_page(request):
    settings_obj = PortfolioSettings.load()
    is_admin = request.user.is_authenticated

    # 비공개 설정이면 관리자만 열람
    if not settings_obj.is_public and not is_admin:
        raise Http404()

    profile = Profile.objects.first()

    edu = list(PortfolioEducation.objects.filter(is_active=True))
    bars = list(PortfolioSkillBar.objects.filter(is_active=True))
    tags = list(PortfolioSkillTag.objects.filter(is_active=True))
    awards = list(PortfolioAward.objects.filter(is_active=True))
    activities = list(PortfolioActivity.objects.filter(is_active=True))
    projects = list(PortfolioProject.objects.filter(is_active=True))
    langs = list(PortfolioLanguage.objects.filter(is_active=True))

    # 고정 타입별 콘텐츠 유무 (비어 있으면 자동 제외)
    has_content = {
        "education": bool(edu),
        "skills": bool(bars or tags),
        "awards": bool(awards),
        "activities": bool(activities),
        "projects": bool(projects),
        "languages": bool(langs),
    }

    # PortfolioSection 순서대로 노출할 섹션 구성
    sections = []
    num = 0
    for sec in PortfolioSection.objects.filter(is_visible=True):
        if sec.kind == "contact":
            pass  # 항상
        elif sec.kind == "custom":
            if not (sec.body.strip() or sec.title):
                continue
        else:
            if not has_content.get(sec.kind):
                continue
        num += 1
        item = {
            "kind": sec.kind,
            "anchor": sec.anchor,
            "title": sec.title,
            "title_en": sec.title_en,
            "num": f"{num:02d}",
        }
        if sec.kind == "custom":
            item["body_html"] = _md(sec.body)
        sections.append(item)

    has_mermaid = any("language-mermaid" in s.get("body_html", "") for s in sections)

    ctx = {
        "s": settings_obj,
        "profile": profile,
        "sections": sections,
        "has_mermaid": has_mermaid,
        "education": edu,
        "skill_bars": _grouped(bars),
        "skill_tags": _grouped(tags),
        "awards": awards,
        "activities": activities,
        "projects": projects,
        "languages": langs,
        "is_admin": is_admin,
    }
    return render(request, "portfolio/page.html", ctx)


# ── 편집 허브 ────────────────────────────────────────────

_MODELS = {
    "education": PortfolioEducation,
    "skillbar": PortfolioSkillBar,
    "skilltag": PortfolioSkillTag,
    "award": PortfolioAward,
    "activity": PortfolioActivity,
    "project": PortfolioProject,
    "language": PortfolioLanguage,
}

# 엔티티별 (필드명, 타입) — 타입 int 는 정수 변환
_FIELDS = {
    "education": [("period", str), ("org", str), ("degree", str), ("detail", str),
                  ("badge", str), ("order", int)],
    "skillbar": [("group", str), ("name", str), ("value", int), ("order", int)],
    "skilltag": [("group", str), ("name", str), ("order", int)],
    "award": [("icon", str), ("title", str), ("subtitle", str), ("date", str), ("order", int)],
    "activity": [("period", str), ("title", str), ("detail", str), ("order", int)],
    "project": [("context", str), ("title", str), ("description", str), ("tags", str),
                ("order", int)],
    "language": [("name", str), ("score", str), ("date", str), ("order", int)],
}


def _collect(request, entity):
    data = {}
    for field, caster in _FIELDS[entity]:
        raw = request.POST.get(field, "").strip()
        if caster is int:
            try:
                data[field] = max(0, int(raw or 0))
            except ValueError:
                data[field] = 0
        else:
            data[field] = raw
    return data


@login_required
def portfolio_edit(request):
    settings_obj = PortfolioSettings.load()

    if request.method == "POST":
        entity = request.POST.get("entity")
        action = request.POST.get("action")

        if entity == "section_order":
            ids = [i for i in request.POST.get("order", "").split(",") if i.strip()]
            for pos, pk in enumerate(ids):
                PortfolioSection.objects.filter(pk=pk).update(order=pos)
            messages.success(request, "섹션 순서가 저장되었습니다.")
            return redirect("portfolio:edit")

        if entity == "section":
            if action == "edit":
                sec = get_object_or_404(PortfolioSection, pk=request.POST.get("pk"))
                sec.title = request.POST.get("title", sec.title).strip()
                sec.title_en = request.POST.get("title_en", "").strip()
                sec.is_visible = request.POST.get("is_visible") == "on"
                sec.save()
                messages.success(request, "섹션이 수정되었습니다.")
            elif action == "delete":
                sec = get_object_or_404(PortfolioSection, pk=request.POST.get("pk"))
                if sec.kind == "custom":
                    sec.delete()
                    messages.success(request, "커스텀 섹션이 삭제되었습니다.")
                else:
                    messages.error(request, "고정 섹션은 삭제할 수 없습니다. 숨김으로 처리하세요.")
            return redirect("portfolio:edit")

        if entity == "settings":
            settings_obj.is_public = request.POST.get("is_public") == "on"
            settings_obj.year_label = request.POST.get("year_label", "").strip()
            settings_obj.headline_typing = request.POST.get("headline_typing", "").strip()
            settings_obj.intro = request.POST.get("intro", "").strip()
            settings_obj.hero_tags = request.POST.get("hero_tags", "").strip()
            settings_obj.contact_headline = request.POST.get("contact_headline", "").strip()
            settings_obj.contact_sub = request.POST.get("contact_sub", "").strip()
            settings_obj.born = request.POST.get("born", "").strip()
            settings_obj.blog_url = request.POST.get("blog_url", "").strip()
            settings_obj.save()
            messages.success(request, "설정이 저장되었습니다.")
            return redirect("portfolio:edit")

        model = _MODELS.get(entity)
        if model is None:
            messages.error(request, "알 수 없는 항목입니다.")
            return redirect("portfolio:edit")

        if action == "add":
            model.objects.create(**_collect(request, entity))
            messages.success(request, "항목이 추가되었습니다.")

        elif action == "edit":
            obj = get_object_or_404(model, pk=request.POST.get("pk"))
            for field, value in _collect(request, entity).items():
                setattr(obj, field, value)
            obj.is_active = request.POST.get("is_active") == "on"
            obj.save()
            messages.success(request, "수정되었습니다.")

        elif action == "delete":
            model.objects.filter(pk=request.POST.get("pk")).delete()
            messages.success(request, "삭제되었습니다.")

        return redirect("portfolio:edit")

    ctx = {
        "s": settings_obj,
        "sections_all": PortfolioSection.objects.all(),
        "education": PortfolioEducation.objects.all(),
        "skill_bars": PortfolioSkillBar.objects.all(),
        "skill_tags": PortfolioSkillTag.objects.all(),
        "awards": PortfolioAward.objects.all(),
        "activities": PortfolioActivity.objects.all(),
        "projects": PortfolioProject.objects.all(),
        "languages": PortfolioLanguage.objects.all(),
    }
    return render(request, "portfolio/edit.html", ctx)


# ── 프로젝트 상세 ────────────────────────────────────────

def project_detail(request, slug):
    is_admin = request.user.is_authenticated
    qs = PortfolioProject.objects.all() if is_admin else PortfolioProject.objects.filter(is_active=True)
    project = get_object_or_404(qs, slug=slug)

    body_html = markdown.markdown(
        project.body,
        extensions=["extra", "codehilite", "toc", "fenced_code"],
    )
    profile = Profile.objects.first()
    settings_obj = PortfolioSettings.load()
    return render(request, "portfolio/project_detail.html", {
        "project": project,
        "body_html": body_html,
        "has_mermaid": "language-mermaid" in body_html,
        "profile": profile,
        "s": settings_obj,
        "is_admin": is_admin,
    })


@login_required
def project_edit(request, slug=None):
    """프로젝트 상세 작성/수정 (리치 에디터)."""
    project = get_object_or_404(PortfolioProject, slug=slug) if slug else None

    if request.method == "POST":
        obj = project or PortfolioProject()
        obj.context = request.POST.get("context", "").strip()
        obj.title = request.POST.get("title", "").strip()
        obj.subtitle = request.POST.get("subtitle", "").strip()
        obj.description = request.POST.get("description", "").strip()
        obj.role = request.POST.get("role", "").strip()
        obj.period = request.POST.get("period", "").strip()
        obj.tags = request.POST.get("tags", "").strip()
        obj.github_url = request.POST.get("github_url", "").strip()
        obj.demo_url = request.POST.get("demo_url", "").strip()
        obj.body = request.POST.get("body", "")
        try:
            obj.order = max(0, int(request.POST.get("order", 0) or 0))
        except ValueError:
            obj.order = 0
        obj.is_active = request.POST.get("is_active") == "on"
        if request.FILES.get("cover"):
            obj.cover = request.FILES["cover"]

        if not obj.title:
            messages.error(request, "제목을 입력해주세요.")
            return render(request, "portfolio/project_edit.html", {"project": obj})

        obj.save()
        messages.success(request, "저장되었습니다.")
        return redirect("portfolio:project_detail", slug=obj.slug)

    return render(request, "portfolio/project_edit.html", {"project": project})


@login_required
def section_edit(request, pk=None):
    """커스텀 섹션 작성/수정 (리치 에디터)."""
    section = get_object_or_404(PortfolioSection, pk=pk) if pk else None
    if section and section.kind != "custom":
        messages.error(request, "고정 섹션의 본문은 편집할 수 없습니다.")
        return redirect("portfolio:edit")

    if request.method == "POST":
        obj = section or PortfolioSection(kind="custom")
        obj.title = request.POST.get("title", "").strip()
        obj.title_en = request.POST.get("title_en", "").strip()
        obj.body = request.POST.get("body", "")
        obj.is_visible = request.POST.get("is_visible") == "on"
        if obj.pk is None:
            last = PortfolioSection.objects.order_by("-order").first()
            obj.order = (last.order + 1) if last else 0
        if not obj.title:
            messages.error(request, "제목을 입력해주세요.")
            return render(request, "portfolio/section_edit.html", {"section": obj})
        obj.save()
        messages.success(request, "저장되었습니다.")
        return redirect("portfolio:edit")

    return render(request, "portfolio/section_edit.html", {"section": section})


@login_required
def project_delete(request, slug):
    project = get_object_or_404(PortfolioProject, slug=slug)
    if request.method == "POST":
        project.delete()
        messages.success(request, "삭제되었습니다.")
        return redirect("portfolio:edit")
    return redirect("portfolio:project_detail", slug=slug)
