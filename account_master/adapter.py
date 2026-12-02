from allauth.account.adapter import DefaultAccountAdapter
from ipware import get_client_ip


class CustomAccountAdapter(DefaultAccountAdapter):
    def get_client_ip(self, request):
        ip, _ = get_client_ip(request)
        return ip

    def is_open_for_signup(self, request):
        """Accounts are provisioned by an administrator, never self-registered.

        Closing signup here keeps ``allauth.urls`` mounted, so sign-in, sign-out
        and password reset keep working. The registration route stays reachable
        and renders ``account/signup_closed.html``, which tells the visitor to
        ask an administrator.
        """
        return False
