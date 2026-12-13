"""Tests for configuration loading."""

from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import patch

import pytest

from mac_upkeep.config import (
    Config,
    TaskDef,
    _discover_brewfile,
    _load_defaults,
    load_default_task_names,
    load_task_defs,
    normalize_task_key,
    resolve_variables,
)

# --- TaskDef ---


def test_task_def_defaults():
    td = TaskDef(name="test", description="A test", command="echo hello")
    assert td.frequency == "weekly"
    assert td.enabled is True
    assert td.sudo is False
    assert td.shell == ""
    assert td.require_file == ""
    assert td.timeout == 300
    assert td.detect == ""


# --- _load_defaults ---


def test_load_defaults_returns_all_tasks():
    data = _load_defaults()
    assert "tasks" in data
    assert len(data["tasks"]) == 13
    assert "brew_update" in data["tasks"]
    assert "brew_bundle" in data["tasks"]


def test_load_defaults_has_run_order():
    data = _load_defaults()
    assert "run" in data
    order = data["run"]["order"]
    assert order[0] == "brew_update"
    assert order[-1] == "editor_cache"
    assert len(order) == 13


# --- load_default_task_names ---


def test_load_default_task_names():
    tasks, order = load_default_task_names()
    assert len(tasks) == 13
    assert tasks["brew_update"] == "Update Homebrew package database"
    assert order[0] == "brew_update"
    assert order[-1] == "editor_cache"


# --- resolve_variables ---


def test_resolve_variables_known():
    result = resolve_variables("${HOME}/test", {"HOME": "/users/me"})
    assert result == "/users/me/test"


def test_resolve_variables_multiple():
    result = resolve_variables(
        "${BREW_PREFIX}/bin/mo ${HOME}",
        {"BREW_PREFIX": "/opt/homebrew", "HOME": "/users/me"},
    )
    assert result == "/opt/homebrew/bin/mo /users/me"


def test_resolve_variables_unknown_raises():
    import pytest

    with pytest.raises(ValueError, match="Unknown variable"):
        resolve_variables("${NONEXISTENT}/path", {"HOME": "/users/me"})


def test_resolve_variables_no_vars():
    result = resolve_variables("brew update", {"HOME": "/users/me"})
    assert result == "brew update"


# --- load_task_defs ---


def test_load_task_defs_defaults_only():
    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    task_defs, run_order = load_task_defs(None, variables)
    assert len(task_defs) == 13
    assert "brew_update" in task_defs
    assert task_defs["brew_update"].command == "brew update"
    assert task_defs["brew_update"].detect == "brew"
    assert task_defs["brew_update"].frequency == "weekly"
    assert task_defs["gcloud"].frequency == "monthly"
    assert task_defs["mo_clean"].sudo is False  # 4.0.0: mole runs as the invoking user
    assert task_defs["mo_clean"].command == "/opt/homebrew/bin/mo clean"
    # Mole 1.66 refuses an unattended purge without --yes ("Purge requires confirmation")
    assert task_defs["mo_purge"].command == "/opt/homebrew/bin/mo purge --yes"
    assert task_defs["fisher"].shell == "fish --interactive -c"
    assert run_order[0] == "brew_update"
    assert run_order[-1] == "editor_cache"


def test_load_task_defs_user_override():
    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    user_data = {"tasks": {"gcloud": {"frequency": "weekly"}}}
    task_defs, _ = load_task_defs(user_data, variables)
    # frequency overridden, other fields unchanged
    assert task_defs["gcloud"].frequency == "weekly"
    assert task_defs["gcloud"].command == "gcloud components update --quiet"
    assert task_defs["gcloud"].detect == "gcloud"


def test_load_task_defs_user_disable():
    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    user_data = {"tasks": {"gcloud": {"enabled": False}}}
    task_defs, _ = load_task_defs(user_data, variables)
    assert task_defs["gcloud"].enabled is False
    # Other tasks still enabled
    assert task_defs["brew_update"].enabled is True


def test_load_task_defs_custom_task():
    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    user_data = {
        "tasks": {
            "docker_prune": {
                "description": "Prune Docker",
                "command": "docker system prune -f",
                "detect": "docker",
                "frequency": "monthly",
            }
        }
    }
    task_defs, run_order = load_task_defs(user_data, variables)
    assert "docker_prune" in task_defs
    assert task_defs["docker_prune"].command == "docker system prune -f"
    assert task_defs["docker_prune"].frequency == "monthly"
    # Custom tasks auto-appended to default order
    assert "docker_prune" in run_order
    assert run_order[-1] == "docker_prune"


def test_load_task_defs_user_run_order():
    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    user_data = {"run": {"order": ["brew_update", "gcloud"]}}
    _, run_order = load_task_defs(user_data, variables)
    assert run_order == ["brew_update", "gcloud"]


def test_load_task_defs_env_override(monkeypatch):
    monkeypatch.setenv("MAC_UPKEEP_GCLOUD", "false")
    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    task_defs, _ = load_task_defs(None, variables)
    assert task_defs["gcloud"].enabled is False
    assert task_defs["brew_update"].enabled is True


def test_load_task_defs_env_frequency_override(monkeypatch):
    monkeypatch.setenv("MAC_UPKEEP_GCLOUD_FREQUENCY", "weekly")
    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    task_defs, _ = load_task_defs(None, variables)
    assert task_defs["gcloud"].frequency == "weekly"


# --- Detect auto-inference ---


def test_detect_auto_inference_simple():
    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    user_data = {
        "tasks": {
            "docker_prune": {
                "description": "Prune Docker",
                "command": "docker system prune -f",
                "frequency": "monthly",
            }
        }
    }
    task_defs, _ = load_task_defs(user_data, variables)
    assert task_defs["docker_prune"].detect == "docker"


def test_detect_auto_inference_with_variables():
    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    # mo_purge has no explicit detect in defaults.toml — wait, it does.
    # Use a custom task with a path command to test variable resolution + inference
    user_data = {
        "tasks": {
            "custom_bin": {
                "description": "Run custom",
                "command": "${BREW_PREFIX}/bin/custom arg1",
                "frequency": "weekly",
            }
        }
    }
    task_defs, _ = load_task_defs(user_data, variables)
    assert task_defs["custom_bin"].detect == "/opt/homebrew/bin/custom"


def test_detect_preserves_explicit():
    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    task_defs, _ = load_task_defs(None, variables)
    # gcloud has explicit detect="gcloud" in defaults.toml
    assert task_defs["gcloud"].detect == "gcloud"
    # brew_update has explicit detect="brew"
    assert task_defs["brew_update"].detect == "brew"


# --- Validation ---


def test_validation_empty_command():
    import pytest

    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    user_data = {
        "tasks": {
            "bad_task": {
                "description": "No command",
                "command": "",
                "frequency": "weekly",
            }
        }
    }
    with pytest.raises(ValueError, match="has no command or handler"):
        load_task_defs(user_data, variables)


def test_validation_command_and_handler_conflict(monkeypatch):
    import pytest

    monkeypatch.setattr("mac_upkeep.tasks.KNOWN_HANDLERS", {"stub", "git_sync", "editor_cache"})
    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    user_data = {
        "tasks": {
            "conflict": {
                "description": "both set",
                "command": "echo hi",
                "handler": "stub",
            }
        }
    }
    with pytest.raises(ValueError, match="cannot set both 'command' and 'handler'"):
        load_task_defs(user_data, variables)


def test_validation_unknown_handler(monkeypatch):
    import pytest

    # Keep default handlers registered so default tasks validate; only "nope" is unknown
    monkeypatch.setattr("mac_upkeep.tasks.KNOWN_HANDLERS", {"git_sync", "editor_cache"})
    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    user_data = {
        "tasks": {
            "mystery": {
                "description": "unknown handler",
                "command": "",
                "handler": "nope",
            }
        }
    }
    with pytest.raises(ValueError, match="unknown handler 'nope'"):
        load_task_defs(user_data, variables)


def test_validation_accepts_handler_with_empty_command(monkeypatch):
    monkeypatch.setattr("mac_upkeep.tasks.KNOWN_HANDLERS", {"stub", "git_sync", "editor_cache"})
    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    user_data = {
        "tasks": {
            "handler_task": {
                "description": "handler-driven",
                "command": "",
                "handler": "stub",
                "detect": "git",
            }
        }
    }
    task_defs, _ = load_task_defs(user_data, variables)
    assert task_defs["handler_task"].handler == "stub"
    assert task_defs["handler_task"].command == ""


def test_validation_invalid_frequency():
    import pytest

    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    user_data = {
        "tasks": {
            "bad_freq": {
                "description": "Bad frequency",
                "command": "echo hello",
                "frequency": "yearly",
            }
        }
    }
    with pytest.raises(ValueError, match="must be 'daily', 'weekly', or 'monthly'"):
        load_task_defs(user_data, variables)


def test_validation_accepts_daily_frequency():
    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    user_data = {
        "tasks": {
            "daily_task": {
                "description": "Daily task",
                "command": "echo hello",
                "frequency": "daily",
            }
        }
    }
    task_defs, _ = load_task_defs(user_data, variables)
    assert task_defs["daily_task"].frequency == "daily"


def test_validation_run_order_unknown_task():
    import pytest

    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    user_data = {"run": {"order": ["brew_update", "nonexistent_task"]}}
    with pytest.raises(ValueError, match="unknown task 'nonexistent_task'"):
        load_task_defs(user_data, variables)


# --- Custom task ordering ---


def test_custom_task_appended_to_default_order():
    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    user_data = {
        "tasks": {
            "my_task": {
                "description": "My task",
                "command": "echo hello",
                "frequency": "weekly",
            }
        }
    }
    _, run_order = load_task_defs(user_data, variables)
    # Custom task appended after all default tasks
    assert "my_task" in run_order
    assert run_order[-1] == "my_task"
    assert len(run_order) == 14


def test_custom_task_not_duplicated_with_explicit_order():
    variables = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}
    user_data = {
        "tasks": {
            "my_task": {
                "description": "My task",
                "command": "echo hello",
                "frequency": "weekly",
            }
        },
        "run": {"order": ["brew_update", "my_task"]},
    }
    _, run_order = load_task_defs(user_data, variables)
    assert run_order == ["brew_update", "my_task"]
    assert run_order.count("my_task") == 1


# --- Config.load ---


def test_load_nonexistent_config_returns_defaults():
    config = Config.load(Path("/nonexistent/config.toml"))
    assert len(config.task_defs) == 13
    assert config.run_order[0] == "brew_update"
    assert config.is_enabled("brew_update") is True
    assert config.get_frequency("gcloud") == "monthly"


def test_load_editor_cache_apps(tmp_path):
    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text(
        "[[editor_cache.apps]]\n"
        'name = "Notion"\n'
        'process = "Notion"\n'
        "min_size_mb = 0\n"
        'targets = ["~/Library/Application Support/Notion/X"]\n'
    )
    config = Config.load(cfg_path)
    assert len(config.editor_cache_apps) == 1
    app = config.editor_cache_apps[0]
    assert app["name"] == "Notion"
    assert app["process"] == "Notion"
    assert app["targets"] == ["~/Library/Application Support/Notion/X"]


_GOOD_APP = (
    'name = "Zed"\nprocess = "zed"\nmin_size_mb = 2048\n'
    'targets = ["~/Library/Application Support/Zed/node/cache"]\n'
)


@pytest.mark.parametrize(
    "body,field",
    [
        ('editor_cache = "Notion"\n', "editor_cache must be a table"),
        ('[editor_cache]\napps = "Notion"\n', "editor_cache.apps must be a list of tables"),
        ("[editor_cache]\napps = [1]\n", r"editor_cache.apps\[0\] must be a table"),
        ("[[editor_cache.apps]]\n" + _GOOD_APP.replace('name = "Zed"\n', ""), r"\.name"),
        ("[[editor_cache.apps]]\n" + _GOOD_APP.replace('"Zed"', "1"), r"\.name"),
        ("[[editor_cache.apps]]\n" + _GOOD_APP.replace('"zed"', '""'), r"\.process"),
        ("[[editor_cache.apps]]\n" + _GOOD_APP.replace("2048", '"2048"'), r"\.min_size_mb"),
        ("[[editor_cache.apps]]\n" + _GOOD_APP.replace("2048", "-1"), r"\.min_size_mb"),
        ("[[editor_cache.apps]]\n" + _GOOD_APP.replace("2048", "true"), r"\.min_size_mb"),
        ("[[editor_cache.apps]]\n" + _GOOD_APP.replace("2048", "2.5"), r"\.min_size_mb"),
        (
            "[[editor_cache.apps]]\n"
            + _GOOD_APP.replace('["~/Library/Application Support/Zed/node/cache"]', '"~/x/y"'),
            r"\.targets",
        ),
        (
            "[[editor_cache.apps]]\n"
            + _GOOD_APP.replace('["~/Library/Application Support/Zed/node/cache"]', "[]"),
            r"\.targets",
        ),
        ("[[editor_cache.apps]]\n" + _GOOD_APP + "target = []\n", r"\.target\b"),
        (
            "[[editor_cache.apps]]\n" + _GOOD_APP + "[[editor_cache.apps]]\n" + "name = 'x'\n",
            r"editor_cache.apps\[1\]",
        ),
    ],
)
def test_editor_cache_apps_malformed_fails_at_load(tmp_path, body, field):
    # Issue #110: fail loud at load with the field named, not inside the handler at
    # run time, where it became a generic internal error feeding retry backoff.
    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text(body)
    with pytest.raises(ValueError, match=field):
        Config.load(cfg_path)


def test_editor_cache_apps_min_size_defaults_to_zero(tmp_path):
    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text("[[editor_cache.apps]]\n" + _GOOD_APP.replace("min_size_mb = 2048\n", ""))
    app = Config.load(cfg_path).editor_cache_apps[0]
    assert app["min_size_mb"] == 0


def test_editor_cache_default_apps_pass_the_validator():
    # STOP condition from #110: if the built-ins failed, the validator would be wrong.
    from mac_upkeep.config import _editor_cache_apps
    from mac_upkeep.editor_cache import DEFAULT_APPS

    assert _editor_cache_apps({"apps": DEFAULT_APPS}) == DEFAULT_APPS


def test_load_editor_cache_apps_absent_defaults_empty(tmp_path):
    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text('[tasks.brew_update]\nfrequency = "monthly"\n')
    config = Config.load(cfg_path)
    assert config.editor_cache_apps == []


def test_config_is_enabled():
    config = Config.load(Path("/nonexistent/config.toml"))
    assert config.is_enabled("brew_update") is True
    # Fails CLOSED. Callers derive the key from a real TaskDef via normalize_task_key,
    # so a miss means the keyspaces diverged -- which must never resolve to "run it".
    assert config.is_enabled("unknown_task") is False


def test_config_get_frequency():
    config = Config.load(Path("/nonexistent/config.toml"))
    assert config.get_frequency("brew_update") == "weekly"
    assert config.get_frequency("gcloud") == "monthly"
    assert config.get_frequency("unknown_task") == "weekly"  # unknown defaults


def test_env_var_disables_task(monkeypatch):
    monkeypatch.setenv("MAC_UPKEEP_GCLOUD", "false")
    config = Config.load(Path("/nonexistent/config.toml"))
    assert not config.is_enabled("gcloud")
    assert config.is_enabled("uv")  # unrelated task stays enabled


def test_env_var_overrides_config(tmp_path):
    config_file = tmp_path / "config.toml"
    config_file.write_text("[tasks.gcloud]\nenabled = true\n")

    with patch.dict("os.environ", {"MAC_UPKEEP_GCLOUD": "false"}):
        config = Config.load(config_file)
    assert not config.is_enabled("gcloud")


def test_toml_config_disables_task(tmp_path):
    config_file = tmp_path / "config.toml"
    config_file.write_text("[tasks.pnpm]\nenabled = false\n")

    config = Config.load(config_file)
    assert not config.is_enabled("pnpm")
    assert config.is_enabled("gcloud")


def test_toml_config_overrides_frequency(tmp_path):
    config_file = tmp_path / "config.toml"
    config_file.write_text('[tasks.gcloud]\nfrequency = "weekly"\n')

    config = Config.load(config_file)
    assert config.get_frequency("gcloud") == "weekly"


def test_brewfile_from_env(monkeypatch):
    monkeypatch.setenv("MAC_UPKEEP_BREWFILE", "/custom/Brewfile")
    config = Config.load(Path("/nonexistent/config.toml"))
    assert config.brewfile == "/custom/Brewfile"


def test_brewfile_from_config(tmp_path):
    config_file = tmp_path / "config.toml"
    config_file.write_text('[paths]\nbrewfile = "/my/Brewfile"\n')

    config = Config.load(config_file)
    assert config.brewfile == "/my/Brewfile"


def test_notify_defaults_to_true():
    config = Config.load(Path("/nonexistent/config.toml"))
    assert config.notify is True
    assert config.notify_sound == "Submarine"


def test_notify_from_toml(tmp_path):
    config_file = tmp_path / "config.toml"
    config_file.write_text('[notifications]\nenabled = false\nsound = "Glass"\n')
    config = Config.load(config_file)
    assert config.notify is False
    assert config.notify_sound == "Glass"


@pytest.mark.parametrize("value", ["true", "1", '["Glass"]'])
def test_notify_sound_must_be_a_string(tmp_path, value):
    # Issue #114: validated at load, not coerced with str().
    config_file = tmp_path / "config.toml"
    config_file.write_text(f"[notifications]\nsound = {value}\n")
    with pytest.raises(ValueError, match="notifications.sound must be a string"):
        Config.load(config_file)


def test_notify_env_var_disables(monkeypatch):
    monkeypatch.setenv("MAC_UPKEEP_NOTIFY", "false")
    config = Config.load(Path("/nonexistent/config.toml"))
    assert config.notify is False


def test_notify_env_var_overrides_toml(tmp_path, monkeypatch):
    config_file = tmp_path / "config.toml"
    config_file.write_text("[notifications]\nenabled = true\n")
    monkeypatch.setenv("MAC_UPKEEP_NOTIFY", "0")
    config = Config.load(config_file)
    assert config.notify is False


@pytest.mark.parametrize("value", ["off", "disabled", "", "none", "false", "0", "no"])
def test_notify_env_var_allowlist_disables(tmp_path, monkeypatch, value):
    # Issue #111: the same truthy allowlist as MAC_UPKEEP_<TASK>. `off`, `disabled`
    # and "" used to fall through the denylist and turn notifications ON.
    config_file = tmp_path / "config.toml"
    config_file.write_text("[notifications]\nenabled = true\n")
    monkeypatch.setenv("MAC_UPKEEP_NOTIFY", value)
    assert Config.load(config_file).notify is False


@pytest.mark.parametrize("value", ["true", "1", "yes", "on", " TRUE "])
def test_notify_env_var_allowlist_enables(tmp_path, monkeypatch, value):
    config_file = tmp_path / "config.toml"
    config_file.write_text("[notifications]\nenabled = false\n")
    monkeypatch.setenv("MAC_UPKEEP_NOTIFY", value)
    assert Config.load(config_file).notify is True


@pytest.mark.parametrize("value", ["yearly", "", "week"])
def test_frequency_env_override_invalid_fails_loud(monkeypatch, value):
    # Issue #111: the TOML path raises on these; the env path used to accept them
    # silently, and tasks.py then treated the unknown frequency as weekly.
    monkeypatch.setenv("MAC_UPKEEP_GCLOUD_FREQUENCY", value)
    with pytest.raises(ValueError, match="MAC_UPKEEP_GCLOUD_FREQUENCY"):
        Config.load(Path("/nonexistent/config.toml"))


def test_frequency_env_override_normalised(monkeypatch):
    monkeypatch.setenv("MAC_UPKEEP_GCLOUD_FREQUENCY", " Monthly ")
    config = Config.load(Path("/nonexistent/config.toml"))
    assert config.get_frequency("gcloud") == "monthly"


def test_frequency_env_override(monkeypatch):
    monkeypatch.setenv("MAC_UPKEEP_GCLOUD_FREQUENCY", "weekly")
    config = Config.load(Path("/nonexistent/config.toml"))
    assert config.get_frequency("gcloud") == "weekly"


# --- F-03: Brewfile discovery must not follow the working directory ---


def test_discover_brewfile_ignores_cwd(tmp_path, monkeypatch):
    """A Brewfile in the process CWD is never auto-discovered.

    `brew bundle` instance_evals a Brewfile as Ruby and this project runs
    `cleanup --force`, so a CWD-relative candidate made any checkout a developer
    happened to be sitting in both a code-execution and a mass-uninstall vector.
    """
    (tmp_path / "Brewfile").write_text('brew "wget"\n')
    monkeypatch.chdir(tmp_path)
    # No Brewfile at either absolute candidate (conftest isolates HOME/XDG).
    assert _discover_brewfile() is None


def test_discover_brewfile_still_finds_absolute_locations(tmp_path, monkeypatch):
    """The legitimate absolute candidates keep working."""
    xdg = Path(os.environ["XDG_CONFIG_HOME"])
    (xdg / "Brewfile").write_text('brew "wget"\n')
    monkeypatch.chdir(tmp_path)
    assert _discover_brewfile() == str(xdg / "Brewfile")


# --- F-09: controls that disable a task must fail closed ---


def test_normalize_task_key_matches_tasks_py_derivation():
    """One keyspace: config keys and tasks.py's lookup key must agree."""
    assert normalize_task_key("DockerPrune") == "dockerprune"
    assert normalize_task_key("Docker Prune") == "docker_prune"
    assert normalize_task_key("brew_update") == "brew_update"


def test_quoted_boolean_enabled_is_rejected(tmp_path):
    """`enabled = "false"` used to leave a truthy string and ENABLE the task."""
    cfg = tmp_path / "config.toml"
    cfg.write_text('[tasks.editor_cache]\nenabled = "false"\n')
    with pytest.raises(ValueError, match="must be bool"):
        Config.load(cfg)


def test_quoted_boolean_sudo_is_rejected(tmp_path):
    """`sudo = "false"` used to be truthy and ADD `sudo -n` to the argv."""
    cfg = tmp_path / "config.toml"
    cfg.write_text('[tasks.brew_update]\nsudo = "false"\n')
    with pytest.raises(ValueError, match="must be bool"):
        Config.load(cfg)


def test_boolean_timeout_is_rejected(tmp_path):
    """bool subclasses int, so `timeout = true` must be caught explicitly."""
    cfg = tmp_path / "config.toml"
    cfg.write_text("[tasks.brew_update]\ntimeout = true\n")
    with pytest.raises(ValueError, match="must be int"):
        Config.load(cfg)


def test_custom_task_fields_are_validated(tmp_path):
    """_parse_task_def gets the same validation as the override branch."""
    cfg = tmp_path / "config.toml"
    cfg.write_text('[tasks.custom]\ncommand = "echo hi"\nenabled = "false"\n')
    with pytest.raises(ValueError, match="must be bool"):
        Config.load(cfg)


def test_capitalised_task_key_can_be_disabled(tmp_path):
    """`[tasks.DockerPrune]` + `enabled = false` must actually disable the task.

    tasks.py lowercases the task name to build its lookup key, so a raw-cased key
    used to miss `is_enabled` entirely and the command ran anyway.
    """
    cfg = tmp_path / "config.toml"
    cfg.write_text('[tasks.DockerPrune]\ncommand = "docker system prune -f"\nenabled = false\n')
    config = Config.load(cfg)
    assert "dockerprune" in config.task_defs
    assert config.is_enabled("dockerprune") is False
    assert "dockerprune" in config.run_order


def test_task_name_collision_is_rejected(tmp_path):
    """Two names normalising to one key would make the winner table-order dependent."""
    cfg = tmp_path / "config.toml"
    cfg.write_text('[tasks."Docker Prune"]\ncommand = "a"\n\n[tasks.docker_prune]\ncommand = "b"\n')
    with pytest.raises(ValueError, match="normalise to"):
        Config.load(cfg)


def test_env_override_uses_truthy_allowlist(monkeypatch):
    """`off`/`disabled`/`""` used to fall through the denylist and ENABLE the task."""
    for value in ("off", "disabled", "", "nope"):
        monkeypatch.setenv("MAC_UPKEEP_UV", value)
        config = Config.load(Path("/nonexistent/config.toml"))
        assert config.is_enabled("uv") is False, value

    for value in ("true", "1", "yes", "ON"):
        monkeypatch.setenv("MAC_UPKEEP_UV", value)
        config = Config.load(Path("/nonexistent/config.toml"))
        assert config.is_enabled("uv") is True, value


# --- F-01/F-02: mole must not be invoked as root ---


def test_mole_tasks_do_not_use_sudo():
    """Neither shipped mole task may carry `sudo`.

    Running the whole tool as root is outside mole's stated threat model, and the
    vulnerable chown path in its base.sh exists ONLY in root mode. This is the
    change that removes the need for a NOPASSWD grant at all.
    """
    config = Config.load(Path("/nonexistent/config.toml"))
    for name in ("mo_clean", "mo_optimize"):
        td = config.task_defs[name]
        assert td.sudo is False, name
        assert "sudo" not in td.description.lower(), name

    # No shipped task may reintroduce it.
    assert [n for n, td in config.task_defs.items() if td.sudo] == []


def test_mo_optimize_is_disabled_by_default():
    """Disabled, not merely de-sudoed.

    bin/optimize.sh calls ensure_sudo_session unconditionally outside dry-run with
    no non-interactive guard, so under launchd it raises an osascript password
    dialog that sits until the task times out -- and unprivileged it achieves
    almost nothing, since its work is root-only.
    """
    config = Config.load(Path("/nonexistent/config.toml"))
    assert config.is_enabled("mo_optimize") is False
    # mo_clean stays on: non-interactively it uses `sudo -n -v`, which never prompts.
    assert config.is_enabled("mo_clean") is True


# --- weekday anchor ---

_VARS = {"BREW_PREFIX": "/opt/homebrew", "BREWFILE": "", "HOME": "/users/me"}


def test_weekday_anchor_loads_and_normalises():
    user_data = {"tasks": {"brew_update": {"weekday": " Monday "}}}
    task_defs, _ = load_task_defs(user_data, _VARS)
    assert task_defs["brew_update"].weekday == "monday"
    config = Config.load()
    config.task_defs["brew_update"].weekday = "sunday"
    assert config.get_weekday("brew_update") == 6
    assert config.get_weekday("gcloud") is None


def test_weekday_anchor_refuses_an_unknown_day():
    with pytest.raises(ValueError, match="weekday must be one of"):
        load_task_defs({"tasks": {"brew_update": {"weekday": "someday"}}}, _VARS)


def test_weekday_anchor_refuses_a_non_weekly_task():
    with pytest.raises(ValueError, match="only applies to frequency = 'weekly'"):
        load_task_defs({"tasks": {"gcloud": {"weekday": "monday"}}}, _VARS)


def test_weekday_anchor_must_be_a_string():
    with pytest.raises(ValueError, match="'weekday' must be str"):
        load_task_defs({"tasks": {"brew_update": {"weekday": 1}}}, _VARS)


# --- [git_sync] branches / fetch_only (4.2.0) ---


def test_git_sync_branches_and_fetch_only_default(tmp_path):
    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text('[git_sync]\nrepos = ["~/a"]\n')
    config = Config.load(cfg_path)
    assert config.git_sync_branches is None  # unset = pull whatever is checked out
    assert config.git_sync_fetch_only == []


def test_git_sync_branches_and_fetch_only_load(tmp_path):
    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text(
        '[git_sync]\nrepos = ["~/a"]\nbranches = ["main", "master"]\nfetch_only = ["~/wiki"]\n'
    )
    config = Config.load(cfg_path)
    assert config.git_sync_branches == ["main", "master"]
    assert config.git_sync_fetch_only == ["~/wiki"]


@pytest.mark.parametrize(
    "line",
    ['branches = "main"', "branches = [1]", 'fetch_only = "~/wiki"', "fetch_only = true"],
)
def test_git_sync_list_settings_reject_wrong_types(tmp_path, line):
    """`branches = "main"` would otherwise become ["m", "a", "i", "n"] and match nothing."""
    cfg_path = tmp_path / "config.toml"
    cfg_path.write_text(f"[git_sync]\n{line}\n")
    with pytest.raises(ValueError, match="must be a list of strings"):
        Config.load(cfg_path)
