import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

# DEBUG 기본값은 False — 프로덕션에서 환경변수 누락 시 안전하게 실패
DEBUG = os.environ.get("DEBUG", "False") == "True"

# SECRET_KEY는 프로덕션에서 반드시 환경변수로 지정. 미설정 시 개발 모드에서만 임시 키 사용
SECRET_KEY = os.environ.get("SECRET_KEY")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "django-insecure-5zpyuta&!r2#eztupru0zxu3di+m8=bcs&)@o8#vag*(^7cdh$"
    else:
        raise RuntimeError(
            "SECRET_KEY 환경변수가 설정되지 않았습니다. 프로덕션에서는 반드시 지정해야 합니다."
        )
ALLOWED_HOSTS = os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1,.vercel.app").split(",")
CSRF_TRUSTED_ORIGINS = os.environ.get("CSRF_TRUSTED_ORIGINS", "https://*.vercel.app").split(",")

# ── 프로덕션 보안 하드닝 (HTTPS 환경에서만 적용, 로컬 HTTP 개발 영향 없음) ──
if not DEBUG:
    # Vercel 등 프록시 뒤에서 HTTPS 인식 (Secure 쿠키·SSL 리다이렉트 정상 동작에 필수)
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_HSTS_SECONDS = 31536000  # 1년
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "core",
    "posts",
    "archive",
    "chatbot",
    "portfolio",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.site_settings",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# 로컬 개발 전용 — SQLite. (배포용 PostgreSQL 배선은 공개용 리포에서 제거됨)
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "ko-kr"
TIME_ZONE = "Asia/Seoul"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Django 5.1에서 STATICFILES_STORAGE·DEFAULT_FILE_STORAGE가 제거됨.
# 두 설정은 지정해도 조용히 무시되므로 STORAGES로만 백엔드를 지정해야 한다.
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

# ── Cache (rate limit용 — 로컬은 DB 캐시 사용) ──
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "django_cache",
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "/login/"
LOGIN_REDIRECT_URL = "/admin-dashboard/"
LOGOUT_REDIRECT_URL = "/"

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")

# ── 챗봇 비용 서킷 브레이커 ────────────────────────────────
# 사이트 전체의 하루 OpenAI 호출 상한(IP 무관 전역 카운터). IP 레이트리밋만으로는
# IP를 바꿔가며 호출하는 분산 트래픽의 과금을 막을 수 없어, 일일 총량으로 방어한다.
# 0(또는 음수)이면 비활성. 초과 시 챗봇은 OpenAI를 호출하지 않고 429로 안내한다.
try:
    CHATBOT_DAILY_CAP = int(os.environ.get("CHATBOT_DAILY_CAP", "50"))
except ValueError:
    CHATBOT_DAILY_CAP = 50
