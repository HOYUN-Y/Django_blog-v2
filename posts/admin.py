from django.contrib import admin
from .models import Category, Tag, Post, PostAttachment

admin.site.register(Category)
admin.site.register(Tag)

@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ["title", "kind", "category", "is_published", "created_at"]
    list_filter = ["kind", "category", "is_published"]
    search_fields = ["title", "excerpt"]
    prepopulated_fields = {"slug": ["title_en"]}
