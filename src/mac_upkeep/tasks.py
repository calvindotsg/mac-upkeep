"""Maintenance task definitions and execution."""

from __future__ import annotations

import fcntl
import json
import logging
import os
import shlex
import shutil
import subprocess
import time
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING

from mac_upkeep.config import Config, TaskDef, load_default_task_names, normalize_task_key
from mac_upkeep.output import TaskResult, strip_control_sequences

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from mac_upkeep.output import Output

logger = logging.getLogger("mac_upkeep")

# Load task names from bundled defaults.toml at import time (for shell completion)
TASKS, _DEFAULT_ORDER = load_default_task_names()
ALL_TASK_NAMES = list(_DEFAULT_ORDER)


# State file for per-task frequency tracking
_xdg_state = os.environ.get("XDG_STATE_HOME", str(Path.home() / ".local" / "state"))
_STATE_DIR = Path(_xdg_state) / "mac-upkeep"
_STATE_FILE = _STATE_DIR / "last-run.json"
# Retry bookkeeping lives beside the success ledger but in its own file: last-run.json
# stays a plain {task: iso-timestamp} map that the dashboard and format_* helpers read.
_RETRY_FILE = _STATE_DIR / "retry-state.json"
FREQUENCY_THRESHOLDS: dict[str, timedelta] = {
    "daily": timedelta(hours=20),
    "weekly": timedelta(days=6),
    "monthly": timedelta(days=27),
}  # buffer for schedule drift


@contextmanager
def run_lock(enabled: bool = True) -> Iterator[bool]:
    """Hold an exclusive, non-blocking lock for a whole run. Yields False if another run has it.

    Several triggers can overlap -- launchd's calendar slot, RunAtLoad after a reboot, a
    second schedule, a manual `mac-upkeep run` -- and two runs racing would both pass the
    frequency gate (state is written only after a task succeeds) and run `brew upgrade`
    or `git pull` concurrently against the same prefix and checkouts. `flock` is released
    by the kernel when the process dies, so a crash can never leave a stale lock behind.
    `_STATE_DIR` is read at call time so test isolation's patch applies.
    """
    if not enabled:
        yield True
        return
    _STATE_DIR.mkdir(parents=True, exist_ok=True)
    with open(_STATE_DIR / "run.lock", "a") as fh:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
            return
        yield True


# Tasks run with an explicit working directory so nothing about where the user
# happened to invoke mac-upkeep can influence them. `brew bundle` in particular
# falls back to $PWD/Brewfile when given a blank --file. "/" matches what launchd
# already provides for the scheduled run, so interactive and scheduled runs agree.
_TASK_CWD = "/"

# On a timeout the child gets SIGTERM, then this long to wind down, and only then
# SIGKILL. `subprocess.run(timeout=)` goes straight to SIGKILL (CPython calls
# `Popen.kill()` in its `except TimeoutExpired` path), which cannot be caught -- so
# every `finally`, signal handler and cleanup path in the child is skipped.
#
# THAT IS NOT A THEORETICAL COST. Homebrew guards its critical sections with
# `ignore_interrupts`, which handles SIGINT and SIGTERM and is powerless against
# SIGKILL. Its `Keg#unlink` deletes the prefix symlinks FIRST and its own linked-keg
# record LAST, so a SIGKILL landing between the two leaves the binary gone and the
# record still claiming the keg is linked. `brew link` then refuses forever with
# "Already linked" -- it tests the record, never the filesystem -- and `brew list`,
# `brew info`, `brew outdated` and `brew bundle` all read that same record, so
# nothing reports the damage. Measured on one machine: `calvindotsg/tap/opensrc`
# silently unreachable three times in three months, twice within a day of a run
# logged here as `timed out` or `Interrupted (signal 15)`.
#
# 10 s is for winding down a critical section, not for finishing the job -- a keg
# link/unlink is milliseconds. A child that ignores SIGTERM still dies, 10 s later.
_TERM_GRACE_SECONDS = 10

# Deliberately NOT `start_new_session=True` + `os.killpg`. Signalling the whole
# process group would also reach grandchildren, but it detaches the child from the
# controlling terminal -- and cli.py's SIGINT handler reaches only the direct child
# (the SystemExit branch below). So a Ctrl-C could leave grandchildren running:
# the same class of orphaned-mid-transaction bug this function exists to prevent.
# The current behaviour already signals only the direct child, so keeping that is
# not a regression, and Homebrew handles SIGTERM by design.


def _run_guarded(
    cmd: list[str],
    *,
    timeout: float,
    grace: float = _TERM_GRACE_SECONDS,
    **popen_kwargs: object,
) -> subprocess.CompletedProcess[str]:
    """`subprocess.run`, except a timeout escalates SIGTERM -> grace -> SIGKILL.

    Raises `subprocess.TimeoutExpired` on expiry exactly as `subprocess.run` does,
    carrying whatever the child had written by then, so callers need no new branch.
    """
    with subprocess.Popen(cmd, **popen_kwargs) as proc:  # type: ignore[call-overload]
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.terminate()
            try:
                # Draining the pipes here is not optional: a child killed while its
                # stdout buffer is full blocks in write() and never reaches its own
                # cleanup, which would defeat the whole point of the SIGTERM.
                stdout, stderr = proc.communicate(timeout=grace)
            except subprocess.TimeoutExpired:
                proc.kill()
                stdout, stderr = proc.communicate()
            raise subprocess.TimeoutExpired(cmd, timeout, output=stdout, stderr=stderr) from None
        except SystemExit:
            # Our own signal handler. Popen.__exit__ would wait for the child with no
            # limit, so an interrupted run hung until launchd killed it, before its
            # summary. Wind the child down the same way a timeout does.
            proc.terminate()
            try:
                proc.communicate(timeout=grace)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.communicate()
            raise
        return subprocess.CompletedProcess(cmd, proc.returncode, stdout, stderr)


# Reason on the result of a task that a signal cut short.
INTERRUPTED = "interrupted"

# How much of a failed task's own output reaches the log without --debug.
_FAILURE_TAIL_LINES = 10

# Failed tasks back off 1h, 2h, 4h, ... capped at their own frequency threshold.
# Without this a permanently-failing task re-runs on every invocation (RunAtLoad,
# manual runs, launchd), because only successes record a timestamp.
_BACKOFF_BASE = timedelta(hours=1)

# Handler registry: task handler name → (config, output, dry_run) -> TaskResult.
# Tasks set handler="<name>" in defaults.toml to dispatch here instead of running a command.
HANDLERS: dict[str, Callable[[Config, Output, bool], TaskResult]] = {}
KNOWN_HANDLERS: set[str] = set()  # kept in sync with HANDLERS; read by config validation


def _register_handlers() -> None:
    """Register built-in handlers. Local import avoids any import-cycle risk."""
    from mac_upkeep import editor_cache, git_sync

    HANDLERS["git_sync"] = git_sync.run_git_sync
    KNOWN_HANDLERS.add("git_sync")

    HANDLERS["editor_cache"] = editor_cache.run_editor_cache
    KNOWN_HANDLERS.add("editor_cache")


_register_handlers()


def _load_state() -> dict[str, str]:
    """Load last-run timestamps. Returns empty dict on missing/corrupt file."""
    try:
        return json.loads(_STATE_FILE.read_text())
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}


def _save_state(state: dict[str, str]) -> None:
    """Write state file."""
    _STATE_DIR.mkdir(parents=True, exist_ok=True)
    _STATE_FILE.write_text(json.dumps(state, indent=2))


def _load_retry_state() -> dict[str, dict]:
    """Load per-task failure bookkeeping. Empty dict on missing/corrupt file."""
    try:
        data = json.loads(_RETRY_FILE.read_text())
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def _save_retry_state(state: dict[str, dict]) -> None:
    _STATE_DIR.mkdir(parents=True, exist_ok=True)
    _RETRY_FILE.write_text(json.dumps(state, indent=2))


def _record_failure(task_key: str) -> None:
    """Increment the consecutive-failure count and stamp the attempt time."""
    state = _load_retry_state()
    entry = state.get(task_key) or {}
    failures = entry.get("failures", 0)
    if not isinstance(failures, int) or failures < 0:
        failures = 0
    state[task_key] = {
        "failures": failures + 1,
        "last_attempt": datetime.now().isoformat(timespec="seconds"),
    }
    _save_retry_state(state)


def _clear_failure(task_key: str) -> None:
    """Drop a task's backoff record after a success."""
    state = _load_retry_state()
    if state.pop(task_key, None) is not None:
        _save_retry_state(state)


def _backoff_until(
    task_key: str, config: Config, retry: dict[str, dict] | None = None
) -> datetime | None:
    """When this task may next be retried, or None if it is not backing off.

    Delay doubles per consecutive failure but never exceeds the task's own
    frequency threshold, so a permanently-failing weekly task settles at weekly
    instead of retrying on every invocation.
    """
    if retry is None:
        retry = _load_retry_state()
    entry = retry.get(task_key)
    if not isinstance(entry, dict):
        return None
    failures = entry.get("failures", 0)
    if not isinstance(failures, int) or failures < 1:
        return None
    try:
        last_attempt = datetime.fromisoformat(entry["last_attempt"])
    except (KeyError, TypeError, ValueError):
        return None
    threshold = FREQUENCY_THRESHOLDS.get(config.get_frequency(task_key), timedelta(days=6))
    # 2**failures grows unboundedly; cap the exponent before it overflows timedelta.
    delay = min(_BACKOFF_BASE * (2 ** min(failures - 1, 20)), threshold)
    due = last_attempt + delay
    return due if due > datetime.now() else None


def _skip_reason(task_key: str, config: Config) -> str | None:
    """Why this task is not eligible right now, or None if it should run.

    Distinguishes retry backoff from ordinary frequency skips so the log does not
    report a task that keeps failing as having "ran recently".
    """
    if _should_run(task_key, config):
        return None
    retry = _load_retry_state()
    if _backoff_until(task_key, config, retry) is not None:
        failures = retry[task_key]["failures"]
        plural = "" if failures == 1 else "s"
        next_str = format_next_run(task_key, config, retry=retry)
        return f"retry backoff after {failures} failure{plural}, next {next_str}"
    return f"ran recently, next {format_next_run(task_key, config)}"


def _frequency_due(task_key: str, config: Config, last_run: datetime) -> datetime:
    """When this task's frequency next makes it eligible, given its last success.

    Unanchored: last success plus the frequency threshold. Anchored (a weekly task
    with `weekday` set): midnight of the first such weekday strictly after the last
    success -- "not yet this week", so a run that slipped to Sunday is due again on
    Monday, not the following Saturday, and a Monday run is not due again until the
    next Monday however many boot-time invocations land in between.
    """
    anchor = config.get_weekday(task_key)
    if anchor is not None and config.get_frequency(task_key) == "weekly":
        day = last_run.replace(hour=0, minute=0, second=0, microsecond=0)
        ahead = (anchor - day.weekday()) % 7 or 7
        return day + timedelta(days=ahead)
    threshold = FREQUENCY_THRESHOLDS.get(config.get_frequency(task_key), timedelta(days=6))
    return last_run + threshold


def _should_run(task_key: str, config: Config) -> bool:
    """Check if enough time has elapsed since last run for this task's frequency."""
    if _backoff_until(task_key, config) is not None:
        return False
    state = _load_state()
    last_run_str = state.get(task_key)
    if not last_run_str:
        return True
    try:
        last_run = datetime.fromisoformat(last_run_str)
    except ValueError:
        return True
    return datetime.now() >= _frequency_due(task_key, config, last_run)


def _update_last_run(task_key: str) -> None:
    """Record successful task completion timestamp."""
    state = _load_state()
    state[task_key] = datetime.now().isoformat(timespec="seconds")
    _save_state(state)


def format_last_run(last_run_str: str | None) -> str:
    """Humanize a last-run ISO timestamp: 'just now', 'Xh ago', 'N days ago', or 'never'."""
    if not last_run_str:
        return "never"
    try:
        last_run = datetime.fromisoformat(last_run_str)
    except ValueError:
        return "never"
    elapsed = datetime.now() - last_run
    if elapsed < timedelta(days=1):
        if elapsed < timedelta(minutes=5):
            return "just now"
        hours = int(elapsed.total_seconds() // 3600)
        if hours == 0:
            return "just now"
        if hours == 1:
            return "1 hour ago"
        return f"{hours}h ago"
    days = elapsed.days
    if days == 1:
        return "1 day ago"
    return f"{days} days ago"


def _format_remaining(remaining: timedelta) -> str:
    """Humanize a positive timedelta as 'in <1h' / 'in Xh' / 'in N days'."""
    if remaining <= timedelta(0):
        return "now"
    if remaining < timedelta(days=1):
        hours = int(remaining.total_seconds() // 3600)
        if hours == 0:
            return "in <1h"
        if hours == 1:
            return "in 1 hour"
        return f"in {hours}h"
    # Ceiling division: matches the original "threshold.days - elapsed.days"
    # arithmetic, where a 25d23h59m remainder reads as "in 26 days".
    days = -(-remaining // timedelta(days=1))
    if days == 1:
        return "in 1 day"
    return f"in {days} days"


def format_next_run(
    task_key: str,
    config: Config,
    state: dict[str, str] | None = None,
    retry: dict[str, dict] | None = None,
) -> str:
    """Return relative time until task is next eligible: 'now', 'in Xh', 'in N days'.

    A task in retry backoff is not eligible even if its frequency has elapsed,
    so the later of the two due times wins.
    """
    if state is None:
        state = _load_state()

    backoff_due = _backoff_until(task_key, config, retry)

    last_run_str = state.get(task_key)
    frequency_due: datetime | None = None
    if last_run_str:
        try:
            last_run = datetime.fromisoformat(last_run_str)
        except ValueError:
            frequency_due = None
        else:
            frequency_due = _frequency_due(task_key, config, last_run)

    due = max((d for d in (backoff_due, frequency_due) if d is not None), default=None)
    if due is None:
        return "now"
    now = datetime.now()
    if due <= now:
        return "now"
    return _format_remaining(due - now)


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences and control characters from task output.

    Kept as the module's public name; the implementation now lives in output.py so
    git_sync shares one sanitiser. It no longer strips colour codes only -- see
    `strip_control_sequences`.
    """
    return strip_control_sequences(text)


def _build_cmd(td: TaskDef) -> list[str]:
    """Convert a TaskDef into a subprocess command list.

    Shell and sudo are composable: both branches merge before the sudo check.
    """
    if td.shell:
        # e.g., "fish --interactive -c" + "fisher update"
        # → ["fish", "--interactive", "-c", "fisher update"]
        cmd = td.shell.split() + [td.command]
    else:
        cmd = shlex.split(td.command)
    if td.sudo:
        cmd = ["sudo", "-n"] + cmd
    return cmd


def run_task(
    name: str,
    cmd: list[str],
    *,
    config: Config,
    output: Output | None = None,
    dry_run: bool = False,
    detect: str = "",
    timeout: int = 300,
) -> TaskResult:
    """Execute a mac-upkeep task with auto-detection and graceful failure.

    All logging/display is delegated to Output. run_task is a pure executor.
    """
    task_key = normalize_task_key(name)

    if not config.is_enabled(task_key):
        return TaskResult(name, "skipped", reason="disabled")

    # Check if the primary command exists
    detect_cmd = detect or cmd[0]
    if not shutil.which(detect_cmd):
        return TaskResult(name, "skipped", reason="not installed")

    if dry_run:
        return TaskResult(name, "ok", reason="dry-run")

    start = time.monotonic()
    # Only the subprocess call is guarded: an OSError raised while *emitting* output
    # is a different fault and must not be reported as an execution failure.
    try:
        result = _run_guarded(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
            cwd=_TASK_CWD,
        )
    except subprocess.TimeoutExpired:
        duration = time.monotonic() - start
        return TaskResult(name, "failed", reason="timed out", duration=duration)
    except OSError as exc:
        # shutil.which() found the command but it could not actually be executed --
        # a shim whose shebang interpreter vanished after a Homebrew Python/Node
        # bump is the routine case. This used to propagate out of the task loop and
        # abort the run, skipping summary() and notify(); under launchd the
        # notification is the user's only feedback channel, so the run failed
        # silently and identically forever. Same reasoning as _run_git's
        # synthetic returncode=124 on timeout.
        duration = time.monotonic() - start
        return TaskResult(name, "failed", reason=f"could not execute: {exc}", duration=duration)

    duration = time.monotonic() - start
    raw_output = strip_ansi(result.stdout + result.stderr).strip()
    if raw_output:
        for line in raw_output.splitlines():
            if output is not None:
                output.task_debug(line)
            else:
                logger.debug("  %s", line)
    if result.returncode != 0:
        if output is not None:
            output.failure_output(name, raw_output.splitlines()[-_FAILURE_TAIL_LINES:])
        return TaskResult(
            name, "failed", reason=f"exit code {result.returncode}", duration=duration
        )

    return TaskResult(name, "ok", duration=duration)


def _run(
    name: str,
    cmd: list[str],
    *,
    config: Config,
    output: Output,
    dry_run: bool,
    force_tasks: set[str] | None = None,
    detect: str = "",
    timeout: int = 300,
) -> TaskResult:
    """Run one task: start → execute → done.

    --force filters to selected tasks. Frequency applies by default;
    forced tasks bypass it. task_start only called for tasks that execute.
    """
    task_key = normalize_task_key(name)

    # --force filters to specific tasks
    if force_tasks is not None and task_key not in force_tasks:
        result = TaskResult(name, "skipped", reason="not selected")
        output.task_done(result)
        return result

    # Frequency: skip if ran recently or backing off (no --force = frequency applies)
    if not dry_run and force_tasks is None:
        reason = _skip_reason(task_key, config)
        if reason:
            result = TaskResult(name, "skipped", reason=reason)
            output.task_done(result)
            return result

    detect_cmd = detect or cmd[0]
    will_run = config.is_enabled(task_key) and shutil.which(detect_cmd) is not None
    if will_run:
        output.task_start(name)
    result = run_task(
        name,
        cmd,
        config=config,
        output=output,
        dry_run=dry_run,
        detect=detect,
        timeout=timeout,
    )
    output.task_done(result)

    # Record timestamp on success (not dry-run)
    if result.status == "ok" and result.reason != "dry-run":
        _update_last_run(task_key)
        _clear_failure(task_key)
    elif result.status == "failed" and not dry_run:
        _record_failure(task_key)

    return result


def _run_handler(
    name: str,
    td: TaskDef,
    *,
    config: Config,
    output: Output,
    dry_run: bool,
    force_tasks: set[str] | None,
) -> TaskResult:
    """Dispatch a handler-driven task. Mirrors _run's filter/frequency/detect contract."""
    task_key = normalize_task_key(name)

    if force_tasks is not None and task_key not in force_tasks:
        result = TaskResult(name, "skipped", reason="not selected")
        output.task_done(result)
        return result

    if not dry_run and force_tasks is None:
        reason = _skip_reason(task_key, config)
        if reason:
            result = TaskResult(name, "skipped", reason=reason)
            output.task_done(result)
            return result

    if not config.is_enabled(task_key):
        result = TaskResult(name, "skipped", reason="disabled")
        output.task_done(result)
        return result

    if td.detect and not shutil.which(td.detect):
        result = TaskResult(name, "skipped", reason="not installed")
        output.task_done(result)
        return result

    output.task_start(name)
    start = time.monotonic()
    result = HANDLERS[td.handler](config, output, dry_run)
    if result.duration == 0.0:
        result = TaskResult(
            result.name,
            result.status,
            reason=result.reason,
            duration=time.monotonic() - start,
        )
    output.task_done(result)

    if result.status == "ok" and not dry_run:
        _update_last_run(task_key)
        _clear_failure(task_key)
    elif result.status == "failed" and not dry_run:
        _record_failure(task_key)

    return result


def run_all_tasks(
    *,
    config: Config,
    output: Output,
    dry_run: bool = False,
    force_tasks: set[str] | None = None,
    results: list[TaskResult] | None = None,
) -> list[TaskResult]:
    """Run all mac-upkeep tasks in order. Returns list of task results.

    Pass `results` to have each result appended as it completes, so a caller can
    still report on the tasks that finished if the loop is interrupted.
    """
    if results is None:
        results = []

    for task_name in config.run_order:
        td = config.task_defs.get(task_name)
        if td is None:
            continue

        # No single task may abort the loop: doing so skips every later task plus
        # output.summary() and notify(), which under launchd is the user's only
        # feedback channel. _run/_run_handler already convert expected failures
        # into TaskResults; this is the backstop for everything else.
        try:
            results.append(
                _dispatch_task(
                    task_name,
                    td,
                    config=config,
                    output=output,
                    dry_run=dry_run,
                    force_tasks=force_tasks,
                )
            )
        except SystemExit:
            # A signal ends the run, but the task it cut must not vanish from the
            # summary. No retry backoff: the task did not fail, so the next run may
            # take it at once.
            r = TaskResult(task_name, "failed", reason=INTERRUPTED)
            output.task_done(r)
            results.append(r)
            raise
        except Exception as exc:  # noqa: BLE001 - deliberate per-task backstop
            logger.debug("task %s raised", task_name, exc_info=True)
            r = TaskResult(task_name, "failed", reason=f"internal error: {exc}")
            output.task_done(r)
            results.append(r)
            if not dry_run:
                _record_failure(normalize_task_key(task_name))

    return results


def _dispatch_task(
    task_name: str,
    td: TaskDef,
    *,
    config: Config,
    output: Output,
    dry_run: bool,
    force_tasks: set[str] | None,
) -> TaskResult:
    """Route one task to its handler or subprocess path."""
    # Handler-dispatched tasks bypass subprocess command building
    if td.handler:
        return _run_handler(
            task_name,
            td,
            config=config,
            output=output,
            dry_run=dry_run,
            force_tasks=force_tasks,
        )

    # A task that DECLARES require_file but whose template resolved to nothing must
    # fail closed. The old guard was `if td.require_file and ...`, which the empty
    # string short-circuited: brew_bundle then ran `--file=`, and Homebrew treats a
    # blank value as absent and falls back to $PWD/Brewfile. It also failed on every
    # run for every user with no Brewfile, burning retry backoff and a notification.
    if td.require_file_declared and not td.require_file:
        r = _require_file_skip(task_name, td, force_tasks, reason="no file configured")
        output.task_done(r)
        return r

    # require_file tasks: check filter → enabled → file exists
    # (preserves current brew_bundle delegation pattern)
    if td.require_file and not Path(td.require_file).is_file():
        r = _require_file_skip(
            task_name, td, force_tasks, reason=f"file not found: {td.require_file}"
        )
        output.task_done(r)
        return r

    return _run(
        task_name,
        _build_cmd(td),
        config=config,
        output=output,
        dry_run=dry_run,
        force_tasks=force_tasks,
        detect=td.detect,
        timeout=td.timeout,
    )


def _require_file_skip(
    task_name: str, td: TaskDef, force_tasks: set[str] | None, *, reason: str
) -> TaskResult:
    """Skip result for a require_file task, preserving filter → enabled → file order."""
    if force_tasks is not None and task_name not in force_tasks:
        return TaskResult(task_name, "skipped", reason="not selected")
    if not td.enabled:
        return TaskResult(task_name, "skipped", reason="disabled")
    return TaskResult(task_name, "skipped", reason=reason)
