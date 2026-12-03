from django.conf import settings
from django.contrib import admin
from django.urls import path, include
from users.views import profile

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("account_master.urls")),
    # The debug plane exists only while DEBUG is on; production must not
    # resolve it at all.
    *([path("__debug__/", include("debug_toolbar.urls"))] if settings.DEBUG else []),
    path("accounts/", include("allauth.urls")),
    path("compromise/", include("compromise_agreement.urls")),
    path("reports/", include("reporting.urls")),
    path("profile/", profile, name="profile"),
]
