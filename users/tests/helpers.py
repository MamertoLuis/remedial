"""Shared test helper for accounts that must pass the role-presence gate.

`role-required-access` refuses an authenticated account whose ``role`` is empty
on every workspace route. A fixture that creates a user without a role therefore
turns every request in its tests into a 403, which reads as a broken view.

``make_user`` makes the role part of the fixture instead of an afterthought.
Pass ``role=""`` when the role-less state itself is what the test is about; that
is the only way to get an account the gate refuses.
"""

from django.contrib.auth import get_user_model

User = get_user_model()

#: Any non-empty role passes the presence gate, which tests presence and not
#: identity. ACCOUNT_OFFICER is the least privileged operational role, so it is
#: the honest default for a fixture that just needs a usable login.
DEFAULT_TEST_ROLE = User.Role.ACCOUNT_OFFICER


def make_user(
    username="testuser",
    role=DEFAULT_TEST_ROLE,
    password="password123",
    **extra_fields,
):
    """Create an account holding an explicit role."""
    return User.objects.create_user(
        username=username,
        password=password,
        role=role,
        **extra_fields,
    )
