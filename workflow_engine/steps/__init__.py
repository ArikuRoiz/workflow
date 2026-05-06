"""Step types.

Each concrete step subclasses Step (base.py) and registers itself via the
@register decorator from registry.py. Importing this package side-effect-
imports every step module so the registry is populated.
"""
# Side-effect imports (populate the registry). Each module ends with @register.
from . import set_variable        # noqa: F401
from . import call_service        # noqa: F401
from . import read_file           # noqa: F401
from . import print_step          # noqa: F401
from . import if_equals           # noqa: F401
from . import if_file_exists      # noqa: F401
from . import exit_step           # noqa: F401
