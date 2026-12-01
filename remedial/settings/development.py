from .base import *

# Development specific settings
DEBUG = True

# Send emails to the terminal instead of a real SMTP server so signup / password
# reset flows (which alloc-based allauth uses to deliver verification emails) do
# not crash with a connection-refused error during local development.
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
DEFAULT_FROM_EMAIL = "noreply@localhost"

# You can override other settings here for development, for example a real
# SMTP backend. Never put credentials in this file: read them from the
# environment (see .env.example) so they stay out of version control.

ACCOUNT_ADAPTER = "account_master.adapter.CustomAccountAdapter"
