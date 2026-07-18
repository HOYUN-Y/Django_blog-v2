from django.contrib import admin
from .models import Profile, Skill, SiteSetting, Experience, ContactMessage, MarqueeKeyword

admin.site.register(Profile)
admin.site.register(Skill)
admin.site.register(SiteSetting)
admin.site.register(Experience)

@admin.register(MarqueeKeyword)
class MarqueeKeywordAdmin(admin.ModelAdmin):
    list_display = ["text", "is_highlight", "order", "is_active"]
    list_editable = ["is_highlight", "order", "is_active"]
    ordering = ["order"]

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ["name", "email", "is_read", "created_at"]
    list_filter = ["is_read"]
    readonly_fields = ["name", "email", "message", "created_at"]
