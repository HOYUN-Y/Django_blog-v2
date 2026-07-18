from django.urls import path
from . import views

app_name = "archive"

urlpatterns = [
    path("", views.archive_list, name="list"),
    path("<int:pk>/access/", views.archive_access, name="access"),
    path("<int:pk>/view/", views.archive_view, name="view"),
    path("manage/", views.archive_manage, name="manage"),
]
