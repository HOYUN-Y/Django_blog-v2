import logging
import uuid
import markdown
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.core.files.storage import default_storage

from .models import Post, Category, Tag

logger = logging.getLogger(__name__)


def post_list(request):
    qs = Post.objects.filter(is_published=True).select_related("category")
    kind = request.GET.get("kind", "all")
    cat = request.GET.get("cat", "all")
    q = request.GET.get("q", "").strip()

    if kind in ("work", "post"):
        qs = qs.filter(kind=kind)
    if cat != "all":
        qs = qs.filter(category__key=cat)
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(excerpt__icontains=q))

    categories = Category.objects.all()
    return render(request, "posts/list.html", {
        "posts": qs,
        "categories": categories,
        "current_kind": kind,
        "current_cat": cat,
        "query": q,
    })


def post_detail(request, slug):
    post = get_object_or_404(Post, slug=slug, is_published=True)
    content_html = markdown.markdown(
        post.content,
        extensions=["extra", "codehilite", "toc", "fenced_code"],
    )
    return render(request, "posts/detail.html", {
        "post": post,
        "content_html": content_html,
        # ```mermaid 블록이 있을 때만 Mermaid.js를 로드한다 (일반 글은 가볍게)
        "has_mermaid": "language-mermaid" in content_html,
        "prev_post": post.get_prev(),
        "next_post": post.get_next(),
    })


@login_required
def post_write(request):
    categories = Category.objects.all()
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        title_en = request.POST.get("title_en", "").strip()
        excerpt = request.POST.get("excerpt", "").strip()
        content = request.POST.get("content", "")
        kind = request.POST.get("kind", "post")
        cat_key = request.POST.get("category", "")
        tag_str = request.POST.get("tags", "")
        read_time = request.POST.get("read_time", "").strip()
        github_url = request.POST.get("github_url", "").strip()
        reference_url = request.POST.get("reference_url", "").strip()
        grad = request.POST.get("grad", "pg-a")
        featured = request.POST.get("featured") == "on"
        is_published = request.POST.get("is_published") == "on"

        if not title:
            messages.error(request, "제목을 입력해주세요.")
            return render(request, "posts/write.html", {"categories": categories})

        category = Category.objects.filter(key=cat_key).first()
        post = Post.objects.create(
            title=title, title_en=title_en, excerpt=excerpt, content=content,
            kind=kind, category=category, read_time=read_time,
            github_url=github_url, reference_url=reference_url,
            grad=grad, featured=featured, is_published=is_published,
        )

        for tag_name in [t.strip() for t in tag_str.split(",") if t.strip()]:
            tag, _ = Tag.objects.get_or_create(name=tag_name)
            post.tags.add(tag)

        if request.FILES.get("thumbnail"):
            post.thumbnail = request.FILES["thumbnail"]
            post.save()

        messages.success(request, f'"{post.title}" 글이 작성되었습니다.')
        return redirect("posts:detail", slug=post.slug)

    return render(request, "posts/write.html", {"categories": categories})


@login_required
def post_edit(request, slug):
    post = get_object_or_404(Post, slug=slug)
    categories = Category.objects.all()

    if request.method == "POST":
        post.title = request.POST.get("title", post.title).strip()
        post.title_en = request.POST.get("title_en", "").strip()
        post.excerpt = request.POST.get("excerpt", "").strip()
        post.content = request.POST.get("content", "")
        post.kind = request.POST.get("kind", "post")
        post.category = Category.objects.filter(key=request.POST.get("category", "")).first()
        post.read_time = request.POST.get("read_time", "").strip()
        post.github_url = request.POST.get("github_url", "").strip()
        post.reference_url = request.POST.get("reference_url", "").strip()
        post.grad = request.POST.get("grad", "pg-a")
        post.featured = request.POST.get("featured") == "on"
        post.is_published = request.POST.get("is_published") == "on"
        if request.FILES.get("thumbnail"):
            post.thumbnail = request.FILES["thumbnail"]
        post.save()

        post.tags.clear()
        for tag_name in [t.strip() for t in request.POST.get("tags", "").split(",") if t.strip()]:
            tag, _ = Tag.objects.get_or_create(name=tag_name)
            post.tags.add(tag)

        messages.success(request, "수정되었습니다.")
        return redirect("posts:detail", slug=post.slug)

    current_tags = ", ".join(post.tags.values_list("name", flat=True))
    return render(request, "posts/write.html", {
        "post": post, "categories": categories, "current_tags": current_tags,
    })


@login_required
@require_POST
def upload_image(request):
    """에디터 이미지 업로드 → Cloudinary URL 반환"""
    file = request.FILES.get("image")
    if not file:
        return JsonResponse({"error": "파일이 없습니다."}, status=400)
    allowed = {"image/jpeg", "image/png", "image/gif", "image/webp"}
    if file.content_type not in allowed:
        return JsonResponse({"error": "이미지 파일만 업로드 가능합니다."}, status=400)
    if file.size > 10 * 1024 * 1024:
        return JsonResponse({"error": "10MB 이하 이미지만 업로드 가능합니다."}, status=400)
    try:
        ext = file.name.rsplit(".", 1)[-1].lower() if "." in file.name else "png"
        path = f"uploads/editor/{uuid.uuid4().hex[:12]}.{ext}"
        saved_path = default_storage.save(path, file)
        return JsonResponse({"url": default_storage.url(saved_path)})
    except Exception:
        logger.exception("image upload failed")
        return JsonResponse({"error": "업로드에 실패했습니다. 잠시 후 다시 시도해주세요."}, status=500)


@login_required
def post_delete(request, slug):
    post = get_object_or_404(Post, slug=slug)
    if request.method == "POST":
        title = post.title
        post.delete()
        messages.success(request, f'"{title}" 글이 삭제되었습니다.')
        return redirect("posts:list")
    return render(request, "posts/confirm_delete.html", {"post": post})
