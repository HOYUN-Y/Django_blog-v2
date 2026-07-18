from django.contrib import admin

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


@admin.register(PortfolioSettings)
class PortfolioSettingsAdmin(admin.ModelAdmin):
    list_display = ("__str__", "is_public", "year_label", "updated_at")


@admin.register(PortfolioSection)
class PortfolioSectionAdmin(admin.ModelAdmin):
    list_display = ("order", "title", "kind", "is_visible")
    list_editable = ("is_visible",)
    ordering = ("order",)


@admin.register(PortfolioEducation)
class PortfolioEducationAdmin(admin.ModelAdmin):
    list_display = ("order", "period", "org", "degree", "badge", "is_active")
    list_editable = ("is_active",)


@admin.register(PortfolioSkillBar)
class PortfolioSkillBarAdmin(admin.ModelAdmin):
    list_display = ("order", "group", "name", "value", "is_active")
    list_editable = ("value", "is_active")


@admin.register(PortfolioSkillTag)
class PortfolioSkillTagAdmin(admin.ModelAdmin):
    list_display = ("order", "group", "name", "is_active")
    list_editable = ("is_active",)


@admin.register(PortfolioAward)
class PortfolioAwardAdmin(admin.ModelAdmin):
    list_display = ("order", "icon", "title", "date", "is_active")
    list_editable = ("is_active",)


@admin.register(PortfolioActivity)
class PortfolioActivityAdmin(admin.ModelAdmin):
    list_display = ("order", "period", "title", "is_active")
    list_editable = ("is_active",)


@admin.register(PortfolioProject)
class PortfolioProjectAdmin(admin.ModelAdmin):
    list_display = ("order", "context", "title", "tags", "is_active")
    list_editable = ("is_active",)


@admin.register(PortfolioLanguage)
class PortfolioLanguageAdmin(admin.ModelAdmin):
    list_display = ("order", "name", "score", "date", "is_active")
    list_editable = ("is_active",)
