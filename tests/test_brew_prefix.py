"""get_brew_prefix() against a real stub `brew` (issue #115).

conftest.py replaces `mac_upkeep.config.get_brew_prefix` for every test, so the real
function is captured here at import time, before any fixture runs.
"""

from __future__ import annotations

import os
import stat
from unittest.mock import patch

import pytest

from mac_upkeep.config import get_brew_prefix as real_get_brew_prefix

FALLBACK = "/opt/homebrew" if os.uname().machine == "arm64" else "/usr/local"


def _stub_brew(tmp_path, body: str) -> str:
    brew = tmp_path / "brew"
    brew.write_text(f"#!/bin/sh\n{body}\n")
    brew.chmod(brew.stat().st_mode | stat.S_IXUSR)
    return str(brew)


@pytest.mark.parametrize(
    "body",
    [
        "exit 1",  # failing brew, no output
        "echo /broken/prefix; exit 1",  # failing brew that still prints something
        "exit 0",  # succeeding brew with empty output
    ],
)
def test_bad_brew_falls_back_to_architecture_default(tmp_path, body):
    brew = _stub_brew(tmp_path, body)
    with patch("mac_upkeep.config.shutil.which", return_value=brew):
        assert real_get_brew_prefix() == FALLBACK


def test_working_brew_prefix_is_used(tmp_path):
    brew = _stub_brew(tmp_path, "echo /custom/prefix")
    with patch("mac_upkeep.config.shutil.which", return_value=brew):
        assert real_get_brew_prefix() == "/custom/prefix"


def test_missing_brew_falls_back(tmp_path):
    with patch("mac_upkeep.config.shutil.which", return_value=None):
        assert real_get_brew_prefix() == FALLBACK


def test_unrunnable_brew_falls_back(tmp_path):
    # A shim whose interpreter vanished raises OSError, the routine trigger named in CLAUDE.md.
    brew = tmp_path / "brew"
    brew.write_text("#!/nonexistent/interpreter\n")
    brew.chmod(0o755)
    with patch("mac_upkeep.config.shutil.which", return_value=str(brew)):
        assert real_get_brew_prefix() == FALLBACK
