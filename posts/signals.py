from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver


@receiver(post_save, sender='posts.Post')
def sync_post_to_chat_document(sender, instance, **kwargs):
    """포스트 저장 시 ChatDocument 자동 생성/갱신"""
    if not instance.is_published:
        # 비공개 포스트는 ChatDocument에서 제거
        try:
            from chatbot.models import ChatDocument
            ChatDocument.objects.filter(source_ref=instance.slug).delete()
        except Exception:
            pass
        return

    try:
        from chatbot.models import ChatDocument
        from posts.rag_text import clean_for_rag
        kind_label = "포트폴리오 프로젝트" if instance.kind == "work" else "블로그 포스트"
        category_label = instance.category.label if instance.category else ""

        content_lines = [
            f"제목: {instance.title}",
            f"종류: {kind_label}",
            f"카테고리: {category_label}",
        ]
        if instance.excerpt:
            content_lines.append(f"요약: {instance.excerpt}")
        content_lines.append("")
        content_lines.append(clean_for_rag(instance.content))

        full_content = "\n".join(content_lines)

        ChatDocument.objects.update_or_create(
            source_ref=instance.slug,
            defaults={
                "title": instance.title,
                "content": full_content,
                "category": "project" if instance.kind == "work" else "post",
            },
        )
    except Exception as e:
        print(f"[signals] ChatDocument 동기화 실패: {e}")


@receiver(post_delete, sender='posts.Post')
def delete_post_chat_document(sender, instance, **kwargs):
    """포스트 삭제 시 ChatDocument도 삭제"""
    try:
        from chatbot.models import ChatDocument
        ChatDocument.objects.filter(source_ref=instance.slug).delete()
    except Exception:
        pass
