"""Ubuntu / GNOME top-bar indicator (needs the AppIndicator extension, on by default in Ubuntu)."""
import subprocess

import gi

gi.require_version("Gtk", "3.0")
try:
    gi.require_version("AyatanaAppIndicator3", "0.1")
    from gi.repository import AyatanaAppIndicator3 as AppIndicator
except ValueError:
    gi.require_version("AppIndicator3", "0.1")
    from gi.repository import AppIndicator3 as AppIndicator
from gi.repository import GLib, Gtk  # noqa: E402

from claude_meter import sessions, usage  # noqa: E402

REFRESH_SECONDS = 60


def _item(menu, label, callback=None):
    item = Gtk.MenuItem(label=label)
    item.set_sensitive(callback is not None)
    if callback:
        item.connect("activate", callback)
    menu.append(item)


def _open(_item, s):
    if not sessions.focus(s):
        subprocess.Popen(["notify-send", "claude-meter",
                          f"Can't switch to {s.app} automatically (Wayland blocks it). Session: {s.cwd}"])


def main():
    ind = AppIndicator.Indicator.new("claude-meter", "utilities-system-monitor-symbolic",
                                     AppIndicator.IndicatorCategory.APPLICATION_STATUS)
    ind.set_status(AppIndicator.IndicatorStatus.ACTIVE)

    def refresh(*_):
        # shortcut: fetch runs on the UI thread (5s timeout); move to a thread if menus feel laggy
        title, lines = usage.summary()
        ind.set_label(title, "5h 100%")
        menu = Gtk.Menu()
        for line in lines:
            _item(menu, line)
        menu.append(Gtk.SeparatorMenuItem())
        active = sessions.list_sessions()
        _item(menu, f"Active sessions ({len(active)})")
        for s in active:
            _item(menu, f"    {s.name} - {s.app}", lambda i, s=s: _open(i, s))
        menu.append(Gtk.SeparatorMenuItem())
        _item(menu, "Refresh", refresh)
        _item(menu, "Quit", lambda _: Gtk.main_quit())
        menu.show_all()
        ind.set_menu(menu)
        return True  # keep the GLib timer running

    refresh()
    GLib.timeout_add_seconds(REFRESH_SECONDS, refresh)
    Gtk.main()
