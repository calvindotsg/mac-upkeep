"""Tests for CLI commands."""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from typer.testing import CliRunner

from mac_upkeep.cli import app

runner = CliRunner()


def test_platform_guard_non_darwin(monkeypatch):
    # Fake Linux for the CLI module only. Patching the global `sys.platform` broke typer >= 0.29:
    # its Pydantic import then looks for a Linux-only sysconfig module that is absent on macOS.
    monkeypatch.setattr("mac_upkeep.cli.sys", SimpleNamespace(platform="linux", stdout=sys.stdout))
    result = runner.invoke(app, ["run", "--dry-run"])
    assert result.exit_code == 1
    assert "requires macOS" in result.output


def test_help_exits_zero():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "mac-upkeep" in result.output.lower()


def test_version_flag():
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0


def test_setup_emits_no_sudoers_rules():
    """setup must never again hand the user a NOPASSWD grant to install.

    The rule named `$BREW_PREFIX/bin/mo`, a bash script inside a user-writable
    Homebrew prefix that transitively sources ~30 more user-owned .sh files, so
    any code already running as the user could rewrite what root would execute.
    A sha256 Digest_Spec does not fix that -- it covers the one entry script, and
    sudoers(5) documents digests as TOCTOU-racy for a user-writable directory.
    """
    result = runner.invoke(app, ["setup"])
    assert result.exit_code == 0
    for forbidden in ("NOPASSWD", "env_keep", "ALL = (root)"):
        assert forbidden not in result.output, forbidden
    # Stronger than a word blocklist: every emitted line must be a comment or
    # blank, so nothing in the output is an installable policy directive at all.
    for line in result.output.splitlines():
        assert not line.strip() or line.lstrip().startswith("#"), line
    # It still prints the thing it is actually for.
    assert "newsyslog" in result.output


def test_setup_username_comes_from_pwd_not_the_environment(monkeypatch):
    """A poisoned LOGNAME must not reach the config lines setup prints.

    getpass.getuser() consults LOGNAME/USER/LNAME/USERNAME before pwd, so anything
    able to set an env var chose what got interpolated -- and the output is piped
    straight into a root-owned config file.
    """
    monkeypatch.setenv("LOGNAME", "evil\n/etc/passwd  root:wheel  666  1  *  $D0  GN")
    monkeypatch.setenv("USER", "evil")
    result = runner.invoke(app, ["setup"])
    assert result.exit_code == 0
    assert "evil" not in result.output
    assert "/etc/passwd" not in result.output


def test_setup_refuses_an_implausible_username(monkeypatch):
    """Defence in depth: even a pathological pwd entry cannot inject a second rule.

    The env vector is closed by reading pwd, so this is the only way to reach the
    validation -- without it the check is untestable and would be deleted as dead.
    """
    import pwd as pwd_module

    real = pwd_module.getpwuid(os.getuid())

    class Hostile:
        pw_name = "ok\n/etc/passwd  root:wheel  666  1  *  $D0  GN"

    monkeypatch.setattr("mac_upkeep.cli.pwd.getpwuid", lambda _uid: Hostile())
    result = runner.invoke(app, ["setup"])
    assert result.exit_code == 1
    assert "/etc/passwd" not in result.stdout
    assert real.pw_name is not None  # sanity: real pwd lookup still works


def test_run_dry_run():
    result = runner.invoke(app, ["run", "--dry-run"])
    assert result.exit_code == 0


def test_tasks_command():
    result = runner.invoke(app, ["tasks"])
    assert result.exit_code == 0
    for name in ["brew_update", "gcloud", "mo_clean", "brew_bundle"]:
        assert name in result.output
    assert "ready" in result.output


def test_tasks_shows_not_found_status(tmp_path):
    config_path = tmp_path / "config.toml"
    with (
        patch("mac_upkeep.cli.DEFAULT_CONFIG_PATH", config_path),
        patch("mac_upkeep.config.get_brew_prefix", return_value="/opt/homebrew"),
        patch("mac_upkeep.cli.shutil.which", return_value=None),
    ):
        result = runner.invoke(app, ["tasks"])
    assert result.exit_code == 0
    assert "not found" in result.output


def test_tasks_handler_without_detect_shows_ready():
    # A handler task has no `detect` binary; even when shutil.which() returns None
    # for everything, it must show "ready" (or "disabled") — never "not found".
    from mac_upkeep.config import Config, TaskDef

    cfg = Config()
    cfg.task_defs = {
        "editor_cache": TaskDef(
            name="editor_cache",
            description="handler task",
            command="",
            handler="editor_cache",
            detect="",
            enabled=True,
        )
    }
    cfg.run_order = ["editor_cache"]
    with (
        patch("mac_upkeep.cli.Config.load", return_value=cfg),
        patch("mac_upkeep.cli.shutil.which", return_value=None),
    ):
        result = runner.invoke(app, ["tasks"])
    assert result.exit_code == 0
    line = next(line for line in result.output.splitlines() if line.startswith("editor_cache"))
    assert "ready" in line
    assert "not found" not in line


def test_force_invalid_shows_valid_tasks():
    result = runner.invoke(app, ["run", "--force", "nonexistent"])
    assert result.exit_code == 1
    assert "Valid tasks:" in result.output


def test_notify_test_command_succeeds():
    from unittest.mock import patch

    with patch("mac_upkeep.cli.notify", return_value=True):
        result = runner.invoke(app, ["notify-test"])
    assert result.exit_code == 0
    assert "Notification sent" in result.output


def test_notify_test_command_fails():
    with patch("mac_upkeep.cli.notify", return_value=False):
        result = runner.invoke(app, ["notify-test"])
    assert result.exit_code == 1
    assert "Notification failed" in result.output


# --- init command ---


def test_init_creates_config(tmp_path):
    config_path = tmp_path / "config.toml"
    with (
        patch("mac_upkeep.cli.DEFAULT_CONFIG_DIR", tmp_path),
        patch("mac_upkeep.cli.DEFAULT_CONFIG_PATH", config_path),
        patch("mac_upkeep.cli.shutil.which", return_value="/opt/homebrew/bin/brew"),
        patch("mac_upkeep.config.get_brew_prefix", return_value="/opt/homebrew"),
    ):
        result = runner.invoke(app, ["init"])
    assert result.exit_code == 0, result.output
    assert config_path.is_file()
    content = config_path.read_text()
    # All-comments — no active TOML lines
    active_lines = [ln for ln in content.splitlines() if ln.strip() and not ln.startswith("#")]
    assert active_lines == []
    assert "mac-upkeep configuration" in content
    assert "Customize" in content


def test_init_shows_detected_tasks(tmp_path):
    config_path = tmp_path / "config.toml"

    def which_side_effect(binary):
        # Only "brew" is detected (also matches resolved full path)
        return "/opt/homebrew/bin/brew" if "brew" in binary else None

    with (
        patch("mac_upkeep.cli.DEFAULT_CONFIG_DIR", tmp_path),
        patch("mac_upkeep.cli.DEFAULT_CONFIG_PATH", config_path),
        patch("mac_upkeep.cli.shutil.which", side_effect=which_side_effect),
        patch("mac_upkeep.config.get_brew_prefix", return_value="/opt/homebrew"),
    ):
        result = runner.invoke(app, ["init"])
    assert result.exit_code == 0, result.output
    content = config_path.read_text()
    assert "Detected tasks" in content
    assert "brew_update" in content
    assert "Not detected" in content
    assert "gcloud" in content


def test_init_errors_if_config_exists(tmp_path):
    config_path = tmp_path / "config.toml"
    config_path.write_text("existing content")
    with (
        patch("mac_upkeep.cli.DEFAULT_CONFIG_DIR", tmp_path),
        patch("mac_upkeep.cli.DEFAULT_CONFIG_PATH", config_path),
    ):
        result = runner.invoke(app, ["init"])
    assert result.exit_code == 1
    assert "already exists" in result.output
    # Existing file unchanged
    assert config_path.read_text() == "existing content"


def test_init_force_overwrites(tmp_path):
    config_path = tmp_path / "config.toml"
    config_path.write_text("old content")
    with (
        patch("mac_upkeep.cli.DEFAULT_CONFIG_DIR", tmp_path),
        patch("mac_upkeep.cli.DEFAULT_CONFIG_PATH", config_path),
        patch("mac_upkeep.cli.shutil.which", return_value=None),
    ):
        result = runner.invoke(app, ["init", "--force"])
    assert result.exit_code == 0
    assert config_path.read_text() != "old content"


# --- show-config command ---


def test_show_config_default_outputs_defaults_toml():
    result = runner.invoke(app, ["show-config", "--default"])
    assert result.exit_code == 0
    assert "[tasks.brew_update]" in result.output
    assert "[tasks.brew_bundle]" in result.output
    assert "[run]" in result.output
    assert "${BREW_PREFIX}" in result.output  # raw vars, not resolved


def test_show_config_no_user_config(tmp_path):
    config_path = tmp_path / "config.toml"
    with patch("mac_upkeep.cli.DEFAULT_CONFIG_PATH", config_path):
        result = runner.invoke(app, ["show-config"])
    assert result.exit_code == 0
    assert "No config file found" in result.output
    assert "mac-upkeep init" in result.output


def test_show_config_user_config(tmp_path):
    config_path = tmp_path / "config.toml"
    config_path.write_text("[tasks.gcloud]\nenabled = false\n")
    with patch("mac_upkeep.cli.DEFAULT_CONFIG_PATH", config_path):
        result = runner.invoke(app, ["show-config"])
    assert result.exit_code == 0
    assert "[tasks.gcloud]" in result.output
    assert "enabled = false" in result.output


# --- notification suppression ---


def test_run_no_notification_when_all_skipped(tmp_path, monkeypatch):
    """Boot scenario: all tasks skip (ran recently) → no notification."""
    state_file = tmp_path / "last-run.json"
    recent = (datetime.now() - timedelta(hours=1)).isoformat(timespec="seconds")
    state = {
        name: recent
        for name in [
            "brew_update",
            "brew_upgrade",
            "gcloud",
            "pnpm",
            "uv",
            "fisher",
            "mo_clean",
            "mo_optimize",
            "mo_purge",
            "brew_cleanup",
            "brew_bundle",
            "git_sync",
        ]
    }
    state_file.write_text(json.dumps(state))
    monkeypatch.setattr("mac_upkeep.tasks._STATE_FILE", state_file)
    with patch("mac_upkeep.cli.notify") as mock_notify:
        result = runner.invoke(app, ["run"])
    assert result.exit_code == 0
    mock_notify.assert_not_called()


# --- status command ---

_MOCK_SVC_INFO = {
    "name": "mac-upkeep",
    "running": False,
    "loaded": True,
    "exit_code": 0,
    "status": "scheduled",
    "cron": {"Month": "*", "Day": "*", "Weekday": 1, "Hour": 12, "Minute": 0},
}


def test_status_shows_service_info():
    """Status shows service state when brew services is available."""
    with patch("mac_upkeep.cli._get_service_info", return_value=_MOCK_SVC_INFO):
        result = runner.invoke(app, ["status"])
    assert result.exit_code == 0
    assert "mac-upkeep v" in result.output
    assert "scheduled" in result.output
    assert "exit: 0" in result.output
    assert "tasks" in result.output


def test_status_graceful_degradation():
    """Status shows task summary even when brew services is unavailable."""
    with patch("mac_upkeep.cli._get_service_info", return_value=None):
        result = runner.invoke(app, ["status"])
    assert result.exit_code == 0
    assert "mac-upkeep v" in result.output
    assert "tasks" in result.output


def test_status_handler_without_detect_not_counted_not_found(tmp_path, monkeypatch):
    """An enabled handler task has no `detect`; status must count it ready, not "not found"."""
    from mac_upkeep.config import Config, TaskDef

    state_file = tmp_path / "last-run.json"
    state_file.write_text("{}")
    monkeypatch.setattr("mac_upkeep.tasks._STATE_FILE", state_file)
    cfg = Config()
    cfg.task_defs = {
        "editor_cache": TaskDef(
            name="editor_cache",
            description="handler task",
            command="",
            handler="editor_cache",
            detect="",
            enabled=True,
        )
    }
    cfg.run_order = ["editor_cache"]
    with (
        patch("mac_upkeep.cli.Config.load", return_value=cfg),
        patch("mac_upkeep.cli._get_service_info", return_value=None),
        patch("mac_upkeep.cli.shutil.which", return_value=None),
    ):
        result = runner.invoke(app, ["status"])
    assert result.exit_code == 0
    assert "not found" not in result.output
    assert "1 ready" in result.output


def test_status_overdue_tasks(tmp_path, monkeypatch):
    """Tasks that have never run appear as overdue in summary."""
    state_file = tmp_path / "last-run.json"
    state_file.write_text("{}")  # empty state — all tasks eligible
    monkeypatch.setattr("mac_upkeep.tasks._STATE_FILE", state_file)

    with patch("mac_upkeep.cli._get_service_info", return_value=None):
        result = runner.invoke(app, ["status"])

    assert result.exit_code == 0
    assert "overdue" in result.output


def test_run_sends_notification_on_activity(tmp_path, monkeypatch):
    """Scheduled run: at least one task ran → notification sent."""
    state_file = tmp_path / "last-run.json"
    monkeypatch.setattr("mac_upkeep.tasks._STATE_FILE", state_file)
    monkeypatch.setattr("mac_upkeep.tasks._STATE_DIR", tmp_path)
    with (
        patch("mac_upkeep.cli.notify") as mock_notify,
        patch("mac_upkeep.tasks.shutil.which", return_value="/usr/bin/echo"),
        patch("mac_upkeep.tasks._run_guarded") as mock_run,
    ):
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")
        result = runner.invoke(app, ["run", "--force", "brew_update"])
    assert result.exit_code == 0
    mock_notify.assert_called_once()


# --- F-12: the log records private repository names, so it must not be world-readable ---


def test_setup_newsyslog_line_is_not_world_readable():
    """git_sync writes failing repo basenames to this log at WARNING.

    The Homebrew log directory is world-traversable and not TCC-gated, unlike
    ~/Library, so 644 exposed private and employer-internal repository names to
    every local uid -- and every rotation recreated the exposure.
    """
    result = runner.invoke(app, ["setup"])
    assert result.exit_code == 0
    newsyslog = [ln for ln in result.output.splitlines() if "newsyslog" in ln or "var/log" in ln]
    joined = "\n".join(newsyslog)
    assert "  640  " in joined
    assert "  644  " not in joined


def test_setup_warns_that_existing_newsyslog_conf_is_not_upgraded():
    """Like the sudoers file, an installed conf and existing logs need a manual fix."""
    result = runner.invoke(app, ["setup"])
    assert "not upgraded" in result.output
    assert "chmod 640" in result.output


# --- F-10: the summary and notification must survive a failing task ---


def test_run_still_notifies_when_a_task_explodes(tmp_path, monkeypatch):
    """An unexpected exception must not suppress the only headless feedback channel."""
    notify_mock = MagicMock()
    monkeypatch.setattr("mac_upkeep.cli.notify", notify_mock)
    monkeypatch.setattr(
        "mac_upkeep.cli.run_all_tasks", MagicMock(side_effect=RuntimeError("kaboom"))
    )
    result = runner.invoke(app, ["run"])
    assert result.exit_code == 1
    notify_mock.assert_called_once()


def test_force_task_names_are_normalised():
    """--force accepts the same case-insensitive form the config keys use."""
    with patch("mac_upkeep.cli.run_all_tasks") as run_mock:
        result = runner.invoke(app, ["run", "--dry-run", "--force", "Brew_Update"])
    assert result.exit_code == 0, result.output
    assert run_mock.call_args[1]["force_tasks"] == {"brew_update"}


def test_force_rejects_unknown_task_after_normalisation():
    result = runner.invoke(app, ["run", "--dry-run", "--force", "No Such Task"])
    assert result.exit_code == 1
    assert "Unknown task(s): no_such_task" in result.output


def test_aborted_run_does_not_notify_success(tmp_path, monkeypatch):
    """A crashed run must not send a "complete" notification."""
    notify_mock = MagicMock()
    monkeypatch.setattr("mac_upkeep.cli.notify", notify_mock)
    monkeypatch.setattr(
        "mac_upkeep.cli.run_all_tasks", MagicMock(side_effect=RuntimeError("kaboom"))
    )
    result = runner.invoke(app, ["run"])
    assert result.exit_code == 1
    notify_mock.assert_called_once()
    title = notify_mock.call_args[0][0]
    assert "complete" not in title.lower(), title


# --- run lock (4.2.0) ---


def test_second_run_exits_zero_while_another_holds_the_lock():
    """Overlapping triggers (calendar, RunAtLoad, manual) must not run tasks twice."""
    from mac_upkeep.tasks import run_lock

    with run_lock() as held, patch("mac_upkeep.cli.run_all_tasks") as run_mock:
        assert held
        result = runner.invoke(app, ["run"])
    assert result.exit_code == 0, result.output
    assert "another run is in progress" in result.output
    run_mock.assert_not_called()


def test_lock_is_released_after_a_run():
    from mac_upkeep.tasks import run_lock

    with patch("mac_upkeep.cli.run_all_tasks"), patch("mac_upkeep.cli.notify"):
        assert runner.invoke(app, ["run"]).exit_code == 0
    with run_lock() as held:
        assert held


def test_dry_run_ignores_the_lock():
    """A preview changes nothing, so it neither waits on nor blocks a real run."""
    from mac_upkeep.tasks import run_lock

    with run_lock() as held, patch("mac_upkeep.cli.run_all_tasks") as run_mock:
        assert held
        result = runner.invoke(app, ["run", "--dry-run"])
    assert result.exit_code == 0, result.output
    run_mock.assert_called_once()


# --- interrupted runs and config errors reach the summary and the notifier ---


def _enable_only(monkeypatch, notify_mock):
    monkeypatch.setattr("mac_upkeep.cli.notify", notify_mock)
    monkeypatch.setattr("mac_upkeep.tasks.shutil.which", lambda _c: "/usr/bin/true")


def test_interrupted_task_is_reported_as_failed(monkeypatch, caplog):
    """A signal during a task must not read as a clean, complete run."""
    notify_mock = MagicMock()
    _enable_only(monkeypatch, notify_mock)
    monkeypatch.setattr("mac_upkeep.tasks._run_guarded", MagicMock(side_effect=SystemExit(130)))
    with caplog.at_level("INFO", logger="mac_upkeep"):
        result = runner.invoke(app, ["run", "--force", "brew_update"])
    assert result.exit_code == 130
    assert "0 ran, 0 skipped, 1 failed" in caplog.text
    assert "brew_update interrupted" in caplog.text
    notify_mock.assert_called_once()
    assert notify_mock.call_args[0][0] == "mac-upkeep: 1 failed"
    assert notify_mock.call_args[1]["subtitle"] == "brew_update"


def test_interrupt_does_not_start_retry_backoff(monkeypatch):
    from mac_upkeep import tasks

    _enable_only(monkeypatch, MagicMock())
    monkeypatch.setattr("mac_upkeep.tasks._run_guarded", MagicMock(side_effect=SystemExit(130)))
    assert runner.invoke(app, ["run", "--force", "brew_update"]).exit_code == 130
    assert tasks._load_retry_state() == {}
    assert tasks._load_state() == {}


def test_interrupt_between_tasks_is_still_a_failure(monkeypatch):
    notify_mock = MagicMock()
    monkeypatch.setattr("mac_upkeep.cli.notify", notify_mock)
    monkeypatch.setattr("mac_upkeep.cli.run_all_tasks", MagicMock(side_effect=SystemExit(130)))
    assert runner.invoke(app, ["run"]).exit_code == 130
    notify_mock.assert_called_once()
    assert notify_mock.call_args[0][0] == "mac-upkeep: 1 failed"


def _write_bad_config():
    from mac_upkeep import config

    config.DEFAULT_CONFIG_PATH.write_text('[tasks.gcloud]\nenabled = "false"\n')


def test_config_error_notifies_and_exits_one(monkeypatch, caplog):
    """A bad config stops every task, so it must not stop in silence."""
    notify_mock = MagicMock()
    monkeypatch.setattr("mac_upkeep.cli.notify", notify_mock)
    _write_bad_config()
    result = runner.invoke(app, ["run"])
    assert result.exit_code == 1
    notify_mock.assert_called_once()
    title, message = notify_mock.call_args[0]
    assert title == "mac-upkeep: config error"
    assert "enabled" in message
    assert "config error:" in caplog.text


def test_config_error_stays_silent_for_dry_run_and_env_off(monkeypatch):
    notify_mock = MagicMock()
    monkeypatch.setattr("mac_upkeep.cli.notify", notify_mock)
    _write_bad_config()
    assert runner.invoke(app, ["run", "--dry-run"]).exit_code == 1
    monkeypatch.setenv("MAC_UPKEEP_NOTIFY", "false")
    assert runner.invoke(app, ["run"]).exit_code == 1
    notify_mock.assert_not_called()
