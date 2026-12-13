"""macOS notifications via terminal-notifier (preferred) or osascript (fallback)."""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
from pathlib import Path

from mac_upkeep.output import TaskResult

logger = logging.getLogger("mac_upkeep")


def notify(
    title: str,
    message: str,
    *,
    subtitle: str = "",
    sound: str = "Submarine",
    activate_bundle_id: str = "",
    open_url: str = "",
) -> bool:
    """Send a macOS notification. Uses terminal-notifier if available, osascript fallback."""
    if shutil.which("terminal-notifier"):
        cmd = ["terminal-notifier", "-title", title, "-message", message, "-group", "mac-upkeep"]
        if subtitle:
            cmd += ["-subtitle", subtitle]
        if sound:
            cmd += ["-sound", sound]
        if activate_bundle_id:
            cmd += ["-activate", activate_bundle_id]
        if open_url:
            cmd += ["-open", open_url]
        # A non-zero exit is a failure too, not only an exception: notify-test reports
        # this boolean, and under launchd the notification is the only feedback.
        try:
            result = subprocess.run(cmd, timeout=5, capture_output=True, stdin=subprocess.DEVNULL)
            if result.returncode == 0:
                return True
            logger.debug("terminal-notifier exited %s, trying osascript", result.returncode)
        except Exception:
            logger.debug("terminal-notifier failed, trying osascript")

    # osascript fallback. The values travel as `on run argv` arguments, never inside
    # the script text: interpolated, a `"` in a task name or sound ends the string
    # literal and the rest runs as AppleScript. The script itself is fixed text.
    args = [message, title]
    script = "display notification (item 1 of argv) with title (item 2 of argv)"
    if subtitle:
        args.append(subtitle)
        script += f" subtitle (item {len(args)} of argv)"
    if sound:
        args.append(sound)
        script += f" sound name (item {len(args)} of argv)"
    try:
        result = subprocess.run(
            ["/usr/bin/osascript", "-e", "on run argv", "-e", script, "-e", "end run", *args],
            timeout=5,
            capture_output=True,
        )
    except Exception:
        logger.debug("Notification delivery failed")
        return False
    if result.returncode != 0:
        logger.debug("osascript exited %s", result.returncode)
        return False
    return True


def detect_terminal_bundle_id() -> str:
    """Detect the current terminal app's bundle ID for notification click activation."""
    cmux_id = os.environ.get("CMUX_BUNDLE_ID")
    if cmux_id:
        return cmux_id
    ghostty_plist = Path("/Applications/Ghostty.app/Contents/Info.plist")
    if ghostty_plist.is_file():
        try:
            result = subprocess.run(
                ["defaults", "read", str(ghostty_plist), "CFBundleIdentifier"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip()
        except Exception:
            pass
    return "com.apple.Terminal"


def format_summary(results: list[TaskResult]) -> tuple[str, str, str]:
    """Build notification (title, message, subtitle) from task results."""
    ok = [r for r in results if r.status == "ok" and r.reason != "dry-run"]
    skipped = [r for r in results if r.status == "skipped"]
    failed = [r for r in results if r.status == "failed"]

    if failed:
        title = f"mac-upkeep: {len(failed)} failed"
        parts = []
        if ok:
            parts.append(f"{len(ok)} ran")
        if skipped:
            parts.append(f"{len(skipped)} skipped")
        message = ", ".join(parts) if parts else "No tasks ran"
        subtitle = ", ".join(r.name for r in failed)
    else:
        title = "mac-upkeep complete"
        parts = []
        if ok:
            parts.append(f"{len(ok)} ran")
        if skipped:
            parts.append(f"{len(skipped)} skipped")
        message = ", ".join(parts) if parts else "No tasks ran"
        subtitle = ""

    return title, message, subtitle
