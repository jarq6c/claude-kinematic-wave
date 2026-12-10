"""Smoke tests for the installed package."""

from importlib.metadata import version

import kinematic_wave_solver


def test_version_is_a_nonempty_string() -> None:
    assert isinstance(kinematic_wave_solver.__version__, str)
    assert kinematic_wave_solver.__version__ != ""


def test_installed_metadata_matches_version_attribute() -> None:
    # hatchling reads __version__ at build time, so the installed metadata
    # must report the same version.
    installed_version = version(kinematic_wave_solver.__name__)
    assert installed_version == kinematic_wave_solver.__version__
