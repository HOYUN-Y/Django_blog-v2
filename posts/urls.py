from django.urls import path
from . import views

app_name = "posts"

urlpatterns = [
    path("", views.post_list, name="list"),
    path("write/", views.post_write, name="write"),
    path("upload-image/", views.upload_image, name="upload_image"),
    path("<str:slug>/", views.post_detail, name="detail"),
    path("<str:slug>/edit/", views.post_edit, name="edit"),
    path("<str:slug>/delete/", views.post_delete, name="delete"),
]
