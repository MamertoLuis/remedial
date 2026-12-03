"""Role-presence gate for the workspace.

`role-required-access` refuses an authenticated account whose ``role`` is empty
on every borrower, loan, exposure, delinquency, strategy, compromise,
litigation, alert, collection, escalation, notice, and report route. The check
is global rather than per-view so a route added later is closed by default.

The exemption set is an allowlist: a role-less account keeps the self-service
account surface so it can identify itself, read that it holds no role, change
its password, and end its session. Every entry carries the reason it is exempt,
because each one is a hole in the gate and a reviewer should see them all.
"""

from django.conf import settings
from django.shortcuts import render
from django.urls import Resolver404, resolve

#: Third-party URLconfs exempted by package prefix. Their URL names change on
#: upgrade, so the package boundary is the stable thing to name.
ALLOWED_URL_MODULES = (
    # allauth owns sign-in, sign-out, password change and reset, email
    # management, and provider callbacks. Confining the exemption to the package
    # keeps a future public page from silently opening the workspace, because
    # that page will not live under allauth.
    "allauth",
    # The Django admin site is the escape hatch for a fresh createsuperuser
    # account that holds no role yet. It carries its own authentication and
    # is_staff check, and `self-service-profile` keeps role and is_staff in
    # agreement, so exempting it does not widen workspace access.
    "django.contrib.admin",
)

#: Project-owned exemptions, enumerated by URL name so a reviewer sees exactly
#: what a role-less account can reach.
ALLOWED_URL_NAMES = (
    # The only workspace page a role-less account may load, and where it learns
    # that an administrator must assign a role.
    "profile",
    # Ends the session from the profile page and the user menu. Without it a
    # role-less account could not sign out.
    "account_logout",
    # The password flows the project links to by name. allauth already exempts
    # them through the package prefix above; naming them keeps the intent
    # explicit if the account surface is ever served from another package.
    "account_change_password",
    "account_reset_password",
)

#: Path prefixes exempted for static and media files. In every deployed posture
#: these are answered above this middleware - WhiteNoise is placed above the
#: authentication stack, and runserver's static handler answers before the view
#: layer - so this is a safety net for a storage backend that routes them.
ALLOWED_PATH_PREFIXES = tuple(
    prefix
    for prefix in (getattr(settings, "STATIC_URL", None), getattr(settings, "MEDIA_URL", None))
    if prefix and prefix != "/"
)


class RoleRequiredMiddleware:
    """Refuse an authenticated request whose account holds no role.

    Anonymous requests pass through: ``LoginRequiredMiddleware`` (placed above
    this one) has already redirected them, and the admin/static exemptions must
    stay reachable. A non-empty role is accepted as-is; this gate asks whether a
    role is present, not whether it is one of the current choices.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            return self.get_response(request)

        if user.role:
            return self.get_response(request)

        if self._is_exempt(request.path_info):
            return self.get_response(request)

        return render(
            request,
            "account_master/403.html",
            {"required_roles": "an assigned role"},
            status=403,
        )

    def _is_exempt(self, path):
        for prefix in ALLOWED_PATH_PREFIXES:
            if path.startswith(prefix):
                return True

        try:
            match = resolve(path)
        except Resolver404:
            return False

        if match.url_name in ALLOWED_URL_NAMES:
            return True

        view_module = getattr(match.func, "__module__", "") or ""
        return any(
            view_module == package or view_module.startswith(package + ".")
            for package in ALLOWED_URL_MODULES
        )
