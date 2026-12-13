"""Tests for macOS notifications."""

from __future__ import annotations

import shutil
import subprocess
from unittest.mock import MagicMock, patch

import pytest

from mac_upkeep.notify import detect_terminal_bundle_id, format_summary, notify
from mac_upkeep.output import TaskResult


def _osa(cmd: list[str]) -> tuple[str, list[str]]:
    """Split an osascript argv into its script text (the -e lines) and its arguments."""
    lines: list[str] = []
    i = 1
    while i < len(cmd) and cmd[i] == "-e":
        lines.append(cmd[i + 1])
        i += 2
    return "\n".join(lines), cmd[i:]


def test_notify_sends_osascript_when_no_terminal_notifier():
    with (
        patch("mac_upkeep.notify.shutil.which", return_value=None),
        patch("mac_upkeep.notify.subprocess.run") as mock_run,
    ):
        mock_run.return_value = MagicMock(returncode=0)
        result = notify("Title", "Message")
    assert result is True
    mock_run.assert_called_once()
    cmd = mock_run.call_args[0][0]
    assert cmd[0] == "/usr/bin/osascript"
    script, args = _osa(cmd)
    assert "display notification" in script
    assert args == ["Message", "Title", "Submarine"]


def test_notify_includes_subtitle():
    with (
        patch("mac_upkeep.notify.shutil.which", return_value=None),
        patch("mac_upkeep.notify.subprocess.run") as mock_run,
    ):
        mock_run.return_value = MagicMock(returncode=0)
        notify("T", "M", subtitle="sub")
    script, args = _osa(mock_run.call_args[0][0])
    assert "subtitle (item 3 of argv)" in script
    assert args[2] == "sub"


def test_notify_includes_sound():
    with (
        patch("mac_upkeep.notify.shutil.which", return_value=None),
        patch("mac_upkeep.notify.subprocess.run") as mock_run,
    ):
        mock_run.return_value = MagicMock(returncode=0)
        notify("T", "M", sound="Glass")
    script, args = _osa(mock_run.call_args[0][0])
    assert "sound name (item 3 of argv)" in script
    assert args[2] == "Glass"


def test_notify_omits_sound_when_empty():
    with (
        patch("mac_upkeep.notify.shutil.which", return_value=None),
        patch("mac_upkeep.notify.subprocess.run") as mock_run,
    ):
        mock_run.return_value = MagicMock(returncode=0)
        notify("T", "M", sound="")
    script, args = _osa(mock_run.call_args[0][0])
    assert "sound name" not in script
    assert args == ["M", "T"]


def test_notify_returns_false_on_exception():
    with (
        patch("mac_upkeep.notify.shutil.which", return_value=None),
        patch("mac_upkeep.notify.subprocess.run", side_effect=Exception("fail")),
    ):
        result = notify("T", "M")
    assert result is False


def test_notify_returns_false_on_timeout():
    import subprocess

    err = subprocess.TimeoutExpired(cmd="osascript", timeout=5)
    with (
        patch("mac_upkeep.notify.shutil.which", return_value=None),
        patch("mac_upkeep.notify.subprocess.run", side_effect=err),
    ):
        result = notify("T", "M")
    assert result is False


def test_format_summary_all_ok():
    results = [TaskResult("gcloud", "ok", duration=2.0), TaskResult("pnpm", "ok", duration=1.0)]
    title, message, subtitle = format_summary(results)
    assert title == "mac-upkeep complete"
    assert "2 ran" in message
    assert subtitle == ""


def test_format_summary_mixed():
    results = [
        TaskResult("gcloud", "ok"),
        TaskResult("uv", "skipped", reason="not installed"),
    ]
    title, message, subtitle = format_summary(results)
    assert title == "mac-upkeep complete"
    assert "1 ran" in message
    assert "1 skipped" in message


def test_format_summary_with_failure():
    results = [
        TaskResult("gcloud", "ok"),
        TaskResult("mo_clean", "failed", reason="exit code 1"),
        TaskResult("uv", "skipped", reason="not installed"),
    ]
    title, message, subtitle = format_summary(results)
    assert "1 failed" in title
    assert "1 ran" in message
    assert "mo_clean" in subtitle


def test_format_summary_excludes_dry_run_from_ok():
    results = [TaskResult("gcloud", "ok", reason="dry-run")]
    title, message, subtitle = format_summary(results)
    assert "No tasks ran" in message


# --- terminal-notifier tests ---


def test_notify_uses_terminal_notifier():
    with (
        patch("mac_upkeep.notify.shutil.which", return_value="/usr/local/bin/terminal-notifier"),
        patch("mac_upkeep.notify.subprocess.run") as mock_run,
    ):
        mock_run.return_value = MagicMock(returncode=0)
        result = notify(
            "Title",
            "Message",
            activate_bundle_id="com.test.app",
            open_url="file:///tmp/test.log",
        )
    assert result is True
    cmd = mock_run.call_args[0][0]
    assert cmd[0] == "terminal-notifier"
    assert "-title" in cmd
    assert "-activate" in cmd
    assert "com.test.app" in cmd
    assert "-open" in cmd
    assert "file:///tmp/test.log" in cmd
    assert "-group" in cmd
    assert "mac-upkeep" in cmd


def test_notify_terminal_notifier_includes_group():
    with (
        patch("mac_upkeep.notify.shutil.which", return_value="/usr/local/bin/terminal-notifier"),
        patch("mac_upkeep.notify.subprocess.run") as mock_run,
    ):
        mock_run.return_value = MagicMock(returncode=0)
        notify("T", "M")
    cmd = mock_run.call_args[0][0]
    idx = cmd.index("-group")
    assert cmd[idx + 1] == "mac-upkeep"


def test_notify_falls_back_to_osascript_on_terminal_notifier_failure():
    call_count = 0

    def side_effect(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise Exception("terminal-notifier failed")
        return MagicMock(returncode=0)

    with (
        patch("mac_upkeep.notify.shutil.which", return_value="/usr/local/bin/terminal-notifier"),
        patch("mac_upkeep.notify.subprocess.run", side_effect=side_effect),
    ):
        result = notify("T", "M")
    assert result is True
    assert call_count == 2


# --- non-zero exit codes (issue #109) ---


def _by_argv(tn_rc: int, osa_rc: int):
    """Answer each notifier by argv[0], so the order of calls cannot drift."""
    calls: list[str] = []

    def run(cmd, *args, **kwargs):
        calls.append(cmd[0])
        rc = tn_rc if cmd[0] == "terminal-notifier" else osa_rc
        return MagicMock(returncode=rc, stdout=b"", stderr=b"")

    return run, calls


def test_osascript_nonzero_exit_returns_false():
    run, calls = _by_argv(tn_rc=0, osa_rc=1)
    with (
        patch("mac_upkeep.notify.shutil.which", return_value=None),
        patch("mac_upkeep.notify.subprocess.run", side_effect=run),
    ):
        assert notify("T", "M") is False
    assert calls == ["/usr/bin/osascript"]


def test_terminal_notifier_nonzero_exit_falls_back_to_osascript():
    run, calls = _by_argv(tn_rc=1, osa_rc=0)
    with (
        patch("mac_upkeep.notify.shutil.which", return_value="/usr/local/bin/terminal-notifier"),
        patch("mac_upkeep.notify.subprocess.run", side_effect=run),
    ):
        assert notify("T", "M") is True
    assert calls == ["terminal-notifier", "/usr/bin/osascript"]


def test_both_notifiers_nonzero_exit_returns_false():
    run, calls = _by_argv(tn_rc=1, osa_rc=1)
    with (
        patch("mac_upkeep.notify.shutil.which", return_value="/usr/local/bin/terminal-notifier"),
        patch("mac_upkeep.notify.subprocess.run", side_effect=run),
    ):
        assert notify("T", "M") is False
    assert calls == ["terminal-notifier", "/usr/bin/osascript"]


def test_notify_test_command_fails_when_notifier_exits_nonzero():
    from typer.testing import CliRunner

    from mac_upkeep.cli import app

    run, _ = _by_argv(tn_rc=1, osa_rc=1)
    with (
        patch("mac_upkeep.notify.shutil.which", return_value="/usr/local/bin/terminal-notifier"),
        patch("mac_upkeep.notify.subprocess.run", side_effect=run),
        patch("mac_upkeep.cli.detect_terminal_bundle_id", return_value="com.apple.Terminal"),
    ):
        result = CliRunner().invoke(app, ["notify-test"])
    assert result.exit_code == 1
    assert "Notification failed" in result.output


# --- AppleScript injection (issue #114) ---

_PAYLOAD = 'x" & (do shell script "touch /tmp/pwned") & "\\'


def test_osascript_values_never_enter_the_script_text():
    with (
        patch("mac_upkeep.notify.shutil.which", return_value=None),
        patch("mac_upkeep.notify.subprocess.run") as mock_run,
    ):
        mock_run.return_value = MagicMock(returncode=0)
        notify(_PAYLOAD + "t", _PAYLOAD + "m", subtitle=_PAYLOAD + "s", sound=_PAYLOAD + "n")
    script, args = _osa(mock_run.call_args[0][0])
    assert "do shell script" not in script
    assert '"' not in script
    assert args == [_PAYLOAD + "m", _PAYLOAD + "t", _PAYLOAD + "s", _PAYLOAD + "n"]


@pytest.mark.skipif(not shutil.which("osacompile"), reason="needs macOS osacompile")
@pytest.mark.parametrize("subtitle,sound", [("", ""), ("s", ""), ("", "Glass"), ("s", "Glass")])
def test_osascript_script_compiles(tmp_path, subtitle, sound):
    # Compiling checks the AppleScript syntax without showing a notification.
    with (
        patch("mac_upkeep.notify.shutil.which", return_value=None),
        patch("mac_upkeep.notify.subprocess.run") as mock_run,
    ):
        mock_run.return_value = MagicMock(returncode=0)
        notify("T", "M", subtitle=subtitle, sound=sound)
    cmd = mock_run.call_args[0][0]
    script, args = _osa(cmd)
    e_args = [a for line in script.split("\n") for a in ("-e", line)]
    out = tmp_path / "n.scpt"
    rc = subprocess.run(["osacompile", "-o", str(out), *e_args], capture_output=True).returncode
    assert rc == 0
    assert len(args) == 2 + bool(subtitle) + bool(sound)


# --- Bundle ID detection tests ---


def test_detect_bundle_id_cmux(monkeypatch):
    monkeypatch.setenv("CMUX_BUNDLE_ID", "com.cmuxterm.app")
    assert detect_terminal_bundle_id() == "com.cmuxterm.app"


def test_detect_bundle_id_ghostty():
    with (
        patch.dict("os.environ", {}, clear=False),
        patch("mac_upkeep.notify.Path") as mock_path,
        patch("mac_upkeep.notify.subprocess.run") as mock_run,
    ):
        # Remove CMUX_BUNDLE_ID if present
        import os

        os.environ.pop("CMUX_BUNDLE_ID", None)
        mock_path.return_value.is_file.return_value = True
        mock_run.return_value = MagicMock(returncode=0, stdout="com.mitchellh.ghostty\n")
        result = detect_terminal_bundle_id()
    assert result == "com.mitchellh.ghostty"


def test_detect_bundle_id_fallback(monkeypatch):
    monkeypatch.delenv("CMUX_BUNDLE_ID", raising=False)
    with patch("mac_upkeep.notify.Path") as mock_path:
        mock_path.return_value.is_file.return_value = False
        result = detect_terminal_bundle_id()
    assert result == "com.apple.Terminal"
