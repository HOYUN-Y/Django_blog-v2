from django.urls import path
from . import views

app_name = "portfolio"

urlpatterns = [
    path("", views.portfolio_page, name="page"),
    path("edit/", views.portfolio_edit, name="edit"),
    path("projects/new/", views.project_edit, name="project_new"),
    path("projects/<str:slug>/", views.project_detail, name="project_detail"),
    path("projects/<str:slug>/edit/", views.project_edit, name="project_edit"),
    path("projects/<str:slug>/delete/", views.project_delete, name="project_delete"),
    path("sections/new/", views.section_edit, name="section_new"),
    path("sections/<int:pk>/edit/", views.section_edit, name="section_edit"),
]
