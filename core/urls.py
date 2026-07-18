from django.urls import path
from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("colophon/", views.colophon, name="colophon"),
    path("contact/", views.contact, name="contact"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
    # 편집 페이지
    path("admin/profile/", views.profile_edit, name="profile_edit"),
    path("admin/skills/", views.skills_edit, name="skills_edit"),
    path("admin/experience/", views.experience_edit, name="experience_edit"),
]
