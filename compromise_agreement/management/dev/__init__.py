"""Development-only commands for compromise agreements, outside discovery.

See ``account_master.management.dev`` for the rationale: Django only discovers
``management/commands/``, so a module here is not deployable by name.
"""

import importlib


def call(name, *args, **options):
    """Run a dev command module by its bare name."""
    module = importlib.import_module(f"{__name__}.{name}")
    return module.Command().handle(*args, **options)
