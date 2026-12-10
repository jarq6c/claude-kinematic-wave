"""Smoke tests for the installed package."""

from importlib.metadata import version

import example_package


def test_version_is_a_nonempty_string() -> None:
    assert isinstance(example_package.__version__, str)
    assert example_package.__version__ != ""


def test_installed_metadata_matches_version_attribute() -> None:
    # hatchling reads __version__ at build time, so the installed metadata
    # must report the same version.
    installed_version = version(example_package.__name__)
    assert installed_version == example_package.__version__
