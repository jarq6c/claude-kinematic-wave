"""Explicit kinematic wave solver for overland flow on a hillslope plane.

The package simulates the outlet hydrograph of a single, uniform overland flow
plane under constant rainfall and infiltration rates, as specified in
``SPEC.md``. The solver is in early development.
"""

# The single source of the package version. hatchling reads it at build time;
# see [tool.hatch.version] in pyproject.toml.
__version__: str = "0.1.0"

__all__ = ["__version__"]
