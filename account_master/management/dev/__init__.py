"""Development-only commands, outside Django's discovery path.

`manage.py` discovers commands in ``management/commands/``, so a module here is
never listed by ``manage.py help`` and cannot be invoked by name in a deployed
environment. Sample data loaders, the snapshot probe, and the duplicate finder
are development tools: they are reachable only from this explicit path, which
``seed_demo`` uses.

Keeping the ``Command`` classes (rather than deleting them) preserves their
``handle()`` bodies unchanged; ``call`` is the supported entry point.
"""

import importlib


def call(name, *args, **options):
    """Run a dev command module by its bare name."""
    module = importlib.import_module(f"{__name__}.{name}")
    return module.Command().handle(*args, **options)
