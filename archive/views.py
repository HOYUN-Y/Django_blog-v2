from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import FileResponse, Http404
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.contrib.auth.hashers import make_password, check_password
from django_ratelimit.decorators import ratelimit

from .models import Document


def archive_list(request):
    docs = Document.objects.filter(is_active=True)
    doc_type = request.GET.get("type", "all")
    if doc_type != "all":
        docs = docs.filter(doc_type=doc_type)
    return render(request, "archive/list.html", {
        "docs": docs,
        "current_type": doc_type,
    })


@ratelimit(key="ip", rate="10/m", method="POST", block=False)
def archive_access(request, pk):
    """접근 코드 검증 → 세션에 허가 저장"""
    doc = get_object_or_404(Document, pk=pk, is_active=True)

    # 비밀번호 없는 자료는 바로 열람
    if not doc.access_password:
        granted = request.session.get("archive_granted", [])
        if pk not in granted:
            granted.append(pk)
            request.session["archive_granted"] = granted
        return render(request, "archive/viewer.html", {"doc": doc})

    if request.method == "POST":
        # 브루트포스 방어: IP 기준 분당 10회 초과 시 차단
        if getattr(request, "limited", False):
            messages.error(request, "시도가 너무 많습니다. 잠시 후 다시 시도해주세요.")
            return render(request, "archive/access.html", {"doc": doc})
        code = request.POST.get("code", "").strip()
        if check_password(code, doc.access_password):
            granted = request.session.get("archive_granted", [])
            if pk not in granted:
                granted.append(pk)
            request.session["archive_granted"] = granted
            return render(request, "archive/viewer.html", {"doc": doc})
        messages.error(request, "접근 코드가 올바르지 않습니다.")
    return render(request, "archive/access.html", {"doc": doc})


@xframe_options_sameorigin
def archive_view(request, pk):
    """세션 검증 후 파일 스트리밍 (URL 비노출)"""
    doc = get_object_or_404(Document, pk=pk, is_active=True)
    granted = request.session.get("archive_granted", [])
    if pk not in granted and not request.user.is_authenticated:
        raise Http404
    # 원격 스토리지(Cloudinary 등)는 파일 미존재·전송차단·네트워크 오류 시
    # FileNotFoundError/ValueError 외에도 IOError·HTTPError 등을 던진다.
    # 어떤 경우든 500이 아니라 404로 정상 처리한다.
    try:
        f = doc.file.open("rb")
    except Exception:
        raise Http404
    response = FileResponse(f, content_type="application/pdf")
    response["Content-Disposition"] = "inline"
    return response


@login_required
def archive_manage(request):
    docs = Document.objects.all()
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "add":
            title = request.POST.get("title", "").strip()
            doc_type = request.POST.get("doc_type", "etc")
            description = request.POST.get("description", "").strip()
            allow_download = request.POST.get("allow_download") == "on"
            raw_pw = request.POST.get("access_password", "").strip()
            file = request.FILES.get("file")
            if title and file:
                doc = Document.objects.create(
                    title=title, doc_type=doc_type, description=description,
                    allow_download=allow_download, file=file,
                    access_password=make_password(raw_pw) if raw_pw else "",
                )
                doc.original_filename = file.name
                doc.save()
                messages.success(request, f'"{title}" 자료가 등록되었습니다.')
        elif action == "edit":
            doc_id = request.POST.get("doc_id")
            doc = get_object_or_404(Document, pk=doc_id)
            doc.title = request.POST.get("title", doc.title).strip()
            doc.doc_type = request.POST.get("doc_type", doc.doc_type)
            doc.description = request.POST.get("description", "").strip()
            doc.allow_download = request.POST.get("allow_download") == "on"
            doc.is_active = request.POST.get("is_active") == "on"
            raw_pw = request.POST.get("access_password", "").strip()
            if raw_pw:
                doc.access_password = make_password(raw_pw)
            elif request.POST.get("clear_password") == "on":
                doc.access_password = ""
            doc.save()
            messages.success(request, f'"{doc.title}" 수정되었습니다.')
        elif action == "delete":
            doc_id = request.POST.get("doc_id")
            Document.objects.filter(pk=doc_id).delete()
            messages.success(request, "삭제되었습니다.")
        return render(request, "archive/manage.html", {"docs": Document.objects.all()})
    return render(request, "archive/manage.html", {"docs": docs})
