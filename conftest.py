"""Explicit preparation for image-dependent integration tests."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
SIZES = {
    "cscience-feature-clip": ("1920x1080",),
    "cscience-feature-clip-spatial": ("640x480", "1920x1440"),
}


def pytest_addoption(parser):
    parser.addoption(
        "--prepare-fixtures",
        action="store_true",
        help="Prepare the shared smoke images for selected CLIP test packages before running.",
    )
    parser.addoption(
        "--fixtures-offline",
        action="store_true",
        help="Use only cached or local files during fixture preparation.",
    )


def pytest_collection_finish(session):
    if session.config.option.collectonly or not session.config.getoption(
        "--prepare-fixtures"
    ):
        return

    from cscience.fixtures import build_fixtures

    for package, sizes in SIZES.items():
        tests = ROOT / "packages" / package / "tests"
        if not any(item.path.is_relative_to(tests) for item in session.items):
            continue
        try:
            build_fixtures(
                package,
                workspace_root=ROOT,
                labels="core-smoke",
                sizes=sizes,
                small_image_mode="upscale",
                offline=session.config.getoption("--fixtures-offline"),
            )
        except (OSError, ValueError, RuntimeError) as exc:
            raise pytest.UsageError(
                f"Could not prepare fixtures for {package}: {exc}"
            ) from exc
