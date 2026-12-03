from .base import *
import environ
import os

# Initialise environment variables
env = environ.Env()
# .env lives at the repository root, next to manage.py (not inside the package).
environ.Env.read_env(os.path.join(PROJECT_ROOT, ".env"))

# Production specific settings
DEBUG = env.bool("DEBUG", default=False)

# SECURITY: fail fast if the secret key is not supplied by the environment.
# No insecure fallback is allowed in production.
SECRET_KEY = env.str("SECRET_KEY")

# Ensure ALLOWED_HOSTS is set in production
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS")

# Database: driven entirely by DATABASE_URL (e.g. postgres://user:pass@host:5432/db)
DATABASES = {"default": env.db("DATABASE_URL")}

# CSRF and Session settings
try:
    CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS")
except environ.ImproperlyConfigured:
    CSRF_TRUSTED_ORIGINS = []

# Security settings
USE_X_FORWARDED_HOST = True
SECURE_BROWSER_XSS_FILTER = env.bool("SECURE_BROWSER_XSS_FILTER", default=True)
# Nginx terminates TLS and forwards X-Forwarded-Proto: https
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=31536000)
SECURE_HSTS_INCLUDE_SUBDOMAINS = env.bool(
    "SECURE_HSTS_INCLUDE_SUBDOMAINS", default=True
)
SECURE_HSTS_PRELOAD = env.bool("SECURE_HSTS_PRELOAD", default=True)
SECURE_CONTENT_TYPE_NOSNIFF = env.bool("SECURE_CONTENT_TYPE_NOSNIFF", default=True)
SESSION_COOKIE_SECURE = env.bool("SESSION_COOKIE_SECURE", default=True)
CSRF_COOKIE_SECURE = env.bool("CSRF_COOKIE_SECURE", default=True)
SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)

# Email backend for production (e.g., SMTP)
EMAIL_BACKEND = env.str(
    "EMAIL_BACKEND", default="django.core.mail.backends.smtp.EmailBackend"
)
EMAIL_HOST = env.str("EMAIL_HOST", default="")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)
EMAIL_USE_SSL = env.bool("EMAIL_USE_SSL", default=False)
EMAIL_HOST_USER = env.str("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env.str("EMAIL_HOST_PASSWORD", default="")
DEFAULT_FROM_EMAIL = env.str("DEFAULT_FROM_EMAIL", default=EMAIL_HOST_USER)

# AllAuth Production Settings
ACCOUNT_DEFAULT_HTTP_PROTOCOL = env.str(
    "ACCOUNT_DEFAULT_HTTP_PROTOCOL", default="https"
)

# ACCOUNT_RATE_LIMITS = False

ACCOUNT_ADAPTER = "account_master.adapter.CustomAccountAdapter"

# Derive the middleware chain from base instead of re-declaring it. The copy
# that used to live here is what let phase-1a's login gate and phase-1a.1's
# role gate go missing: base gained two middlewares and this list silently kept
# the old shape, leaving production unauthenticated while development was
# green. Filtering the debug toolbar is the only production difference, so
# every future base middleware reaches production with no edit here.
DEBUG_TOOLBAR_MIDDLEWARE = "debug_toolbar.middleware.DebugToolbarMiddleware"
MIDDLEWARE = [m for m in MIDDLEWARE if m != DEBUG_TOOLBAR_MIDDLEWARE]

# Same rule for the app registry: production inherits base and removes only the
# development-only app, so a package added to base cannot go missing here.
INSTALLED_APPS = [app for app in INSTALLED_APPS if app != "debug_toolbar"]

print("🔥 USING PRODUCTION SETTINGS 🔥")
