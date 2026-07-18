from .models import Profile, Skill, SiteSetting
from chatbot.models import ChatbotSetting


def site_settings(request):
    profile = Profile.objects.first()
    skills = list(Skill.objects.all())
    settings_qs = SiteSetting.objects.all()
    site_cfg = {s.key: s.value for s in settings_qs}
    ctx = {
        "profile": profile,
        "skills": skills,
        "site_cfg": site_cfg,
        "chatbot_cfg": ChatbotSetting.objects.first(),
    }
    return ctx
