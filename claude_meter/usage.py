"""Reads Claude Code's login and fetches the 5-hour / weekly usage limits."""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

# Undocumented endpoint used by Claude Code's own /usage command; may change without notice.
URL = "https://api.anthropic.com/api/oauth/usage"


class AuthError(Exception):
    pass


def _credentials():
    if sys.platform == "darwin":
        out = subprocess.run(
            ["security", "find-generic-password", "-s", "Claude Code-credentials", "-w"],
            capture_output=True, text=True,
        )
        if out.returncode == 0:
            return json.loads(out.stdout)["claudeAiOauth"]
    config = os.environ.get("CLAUDE_CONFIG_DIR", os.path.expanduser("~/.claude"))
    try:
        with open(os.path.join(config, ".credentials.json")) as f:
            return json.load(f)["claudeAiOauth"]
    except (FileNotFoundError, KeyError):
        raise AuthError("Not logged in - run `claude` and /login")


def fetch():
    creds = _credentials()
    # shortcut: we never refresh the token ourselves (that would rewrite Claude Code's
    # credentials); Claude Code refreshes it whenever it runs. Add refresh if this bites.
    if creds.get("expiresAt", 0) / 1000 < time.time():
        raise AuthError("Login expired - open Claude Code once to refresh it")
    req = urllib.request.Request(URL, headers={
        "Authorization": "Bearer " + creds["accessToken"],
        "anthropic-beta": "oauth-2025-04-20",
        "User-Agent": "claude-meter",
    })
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 401:
            raise AuthError("Login rejected - open Claude Code once to refresh it") from e
        raise


def fmt_reset(dt, now=None):
    now = now or datetime.now(timezone.utc)
    mins = max(0, int((dt - now).total_seconds()) // 60)
    hours, mins = divmod(mins, 60)
    days, hours = divmod(hours, 24)
    left = f"{days}d {hours}h" if days else f"{hours}h {mins}m"
    return f"{dt.astimezone():%a %H:%M} (in {left})"


def _line(label, window, now):
    window = window or {}
    pct, reset = window.get("utilization"), window.get("resets_at")
    if pct is None:
        return f"{label}: no data"
    text = f"{label}: {pct:.0f}% used"
    if reset:
        text += " - resets " + fmt_reset(datetime.fromisoformat(reset), now)
    return text


def summary(fetch=fetch, now=None):
    """Returns (menu bar title, [menu lines])."""
    try:
        data = fetch()
    except AuthError as e:
        return "5h ?", [str(e)]
    except Exception as e:  # network down, endpoint changed, etc.
        return "5h ?", [f"Can't reach Claude: {e}"]
    pct = (data.get("five_hour") or {}).get("utilization")
    title = f"5h {pct:.0f}%" if pct is not None else "5h -"
    return title, [
        _line("5-hour limit", data.get("five_hour"), now),
        _line("Weekly limit", data.get("seven_day"), now),
    ]
