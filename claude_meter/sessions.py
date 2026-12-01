"""Finds running Claude Code sessions and focuses the app (terminal, VS Code, IntelliJ, ...) they run in."""
import os
import shutil
import subprocess
import sys
from collections import namedtuple

import psutil

Session = namedtuple("Session", "pid name cwd app app_path pids")

# Apps that accept a folder argument and focus the window that has it open.
EDITORS = ("code", "cursor", "windsurf", "zed", "idea", "pycharm", "webstorm",
           "goland", "clion", "rider", "phpstorm", "rubymine", "android-studio", "studio")
INIT = ("systemd", "launchd", "init")


def _is_claude(p):
    name = p.info["name"] or ""
    args = p.info["cmdline"] or []
    # native install runs as `claude`; npm install runs as `node .../claude`
    return name == "claude" or (name.startswith("node") and len(args) > 1 and os.path.basename(args[1]) == "claude")


def app_bundle(exe):
    """'/Applications/X.app/Contents/Frameworks/Y.app/...' -> '/Applications/X.app' (outermost bundle)."""
    i = exe.find(".app/")
    return exe[:i + 4] if i != -1 else None


def _owner(chain):
    """The top-most ancestor below init: the app the session's window belongs to."""
    owner = None
    for p in chain:
        if p.pid == 1 or p.name() in INIT:
            break
        owner = p
    return owner


def list_sessions():
    found = []
    for p in psutil.process_iter(["name", "cmdline"]):
        try:
            if _is_claude(p):
                found.append((p, p.parents()))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    pids = {p.pid for p, _ in found}
    sessions = []
    for p, chain in found:
        try:
            if chain and chain[0].pid in pids:
                continue  # a claude spawned by another claude, not a separate session
            owner = _owner(chain)
            exe = owner.exe() if owner else ""
            bundle = app_bundle(exe) if sys.platform == "darwin" else None
            app = os.path.basename(bundle)[:-4] if bundle else (owner.name() if owner else "unknown")
            cwd = p.cwd()
            sessions.append(Session(p.pid, os.path.basename(cwd) or cwd, cwd, app,
                                    bundle or exe, [a.pid for a in chain]))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return sessions


def _is_editor(s):
    name = os.path.basename(s.app_path or s.app).lower()
    return any(e in name.replace(" ", "").replace("visualstudio", "") for e in EDITORS)


def focus(s):
    """Brings the session's window to the front. Returns False if the OS wouldn't let us."""
    if sys.platform == "darwin":
        if not (s.app_path and s.app_path.endswith(".app")):
            return False
        # editors: passing the folder focuses that project's window, not just the app
        subprocess.Popen(["open", "-a", s.app_path] + ([s.cwd] if _is_editor(s) else []))
        return True
    if _is_editor(s):
        cli = shutil.which(os.path.basename(s.app_path or s.app))
        if cli:
            subprocess.Popen([cli, s.cwd])
            return True
    # X11 (and XWayland windows): find a window owned by any ancestor of the session
    if shutil.which("wmctrl"):
        out = subprocess.run(["wmctrl", "-lp"], capture_output=True, text=True).stdout
        for line in out.splitlines():
            wid, _desk, pid = line.split()[:3]
            if pid.isdigit() and int(pid) in s.pids:
                return subprocess.run(["wmctrl", "-ia", wid]).returncode == 0
    return False
