"""Production must not expose the debug plane, and must not lose the gates.

`phase-1a-security-access` installs `LoginRequiredMiddleware` and
`phase-1a.1-security-access` installs `RoleRequiredMiddleware`, both in
``base.py``. ``production.py`` used to re-declare ``MIDDLEWARE`` as a copy,
which silently dropped both: the deployed posture was unauthenticated while
development stayed green. The chain is now derived from base, and these tests
pin both halves of that: the debug toolbar filtered out, the gates kept in.

The debug routes are checked by resolving a freshly imported URLconf under
``DEBUG`` off and on, because ``urlpatterns`` is evaluated at import time.
"""

import io
import importlib
import os
from contextlib import contextmanager, redirect_stdout
from unittest import mock

from django.test import SimpleTestCase, override_settings
from django.urls import Resolver404, clear_url_caches, resolve, reverse

import remedial.urls as urls_module


def load_production_settings():
    """Import ``remedial.settings.production`` with the secrets it requires."""
    env = {
        "SECRET_KEY": "test-secret-key-used-only-by-this-test",
        "ALLOWED_HOSTS": "testserver,localhost",
        "DATABASE_URL": "sqlite:///:memory:",
    }
    with mock.patch.dict(os.environ, env):
        with redirect_stdout(io.StringIO()):  # the module prints its banner
            return importlib.reload(
                importlib.import_module("remedial.settings.production")
            )


@contextmanager
def urlconf_under(debug):
    """Resolve against a URLconf imported with ``settings.DEBUG`` set to debug."""
    with override_settings(DEBUG=debug):
        importlib.reload(urls_module)
        clear_url_caches()
        try:
            yield
        finally:
            importlib.reload(urls_module)
            clear_url_caches()


class ProductionSettingsTests(SimpleTestCase):
    """The production posture filters development tools and keeps both gates."""

    DEBUG_TOOLBAR = "debug_toolbar.middleware.DebugToolbarMiddleware"
    LOGIN_GATE = "django.contrib.auth.middleware.LoginRequiredMiddleware"
    ROLE_GATE = "account_master.middleware.RoleRequiredMiddleware"

    def setUp(self):
        self.production = load_production_settings()

    def test_debug_toolbar_is_not_in_production_middleware(self):
        self.assertNotIn(self.DEBUG_TOOLBAR, self.production.MIDDLEWARE)

    def test_debug_toolbar_is_not_installed_in_production(self):
        self.assertNotIn("debug_toolbar", self.production.INSTALLED_APPS)

    def test_production_keeps_the_authentication_and_role_gates(self):
        """A copied chain dropped both; the derived one cannot."""
        self.assertIn(self.LOGIN_GATE, self.production.MIDDLEWARE)
        self.assertIn(self.ROLE_GATE, self.production.MIDDLEWARE)
        self.assertLess(
            self.production.MIDDLEWARE.index(self.LOGIN_GATE),
            self.production.MIDDLEWARE.index(self.ROLE_GATE),
        )

    def test_production_keeps_the_rest_of_the_base_chain(self):
        """Filtering, not re-declaring: every other base middleware survives."""
        self.assertEqual(
            self.production.MIDDLEWARE,
            [
                m
                for m in self.production.MIDDLEWARE
                if m != self.DEBUG_TOOLBAR
            ],
        )
        self.assertIn(
            "whitenoise.middleware.WhiteNoiseMiddleware",
            self.production.MIDDLEWARE,
        )


class DebugRouteTests(SimpleTestCase):
    """Neither debug route exists when DEBUG is off."""

    DEBUG_PATHS = ("/__debug__/", "/debug-meta/")

    def test_debug_routes_are_unresolvable_outside_debug(self):
        with urlconf_under(debug=False):
            for path in self.DEBUG_PATHS:
                with self.subTest(path=path):
                    with self.assertRaises(Resolver404):
                        resolve(path)

    def test_debug_plane_stays_available_in_development(self):
        """The guard removes the plane from production, not from development."""
        with urlconf_under(debug=True):
            # /__debug__/ itself has no empty route; the panel namespace is the
            # thing the include installs.
            self.assertEqual(reverse("djdt:render_panel"), "/__debug__/render_panel/")

    def test_debug_meta_view_is_gone_entirely(self):
        """The diagnostic view was deleted, not merely unregistered."""
        with self.assertRaises(ModuleNotFoundError):
            importlib.import_module("account_master.views.debug")
