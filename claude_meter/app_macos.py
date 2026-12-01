"""macOS menu bar app (sits in the status area next to the battery icon)."""
import rumps

from claude_meter import sessions, usage

REFRESH_SECONDS = 60


def _open(s):
    if not sessions.focus(s):
        rumps.notification("claude-meter", f"Can't switch to {s.app}", s.cwd)


class App(rumps.App):
    def __init__(self):
        super().__init__("claude-meter", title="5h ...", quit_button=None)
        self.timer = rumps.Timer(self.refresh, REFRESH_SECONDS)
        self.timer.start()

    def refresh(self, _=None):
        # shortcut: fetch runs on the UI thread (5s timeout); move to a thread if menus feel laggy
        title, lines = usage.summary()
        self.title = title
        self.menu.clear()
        items = [rumps.MenuItem(line) for line in lines] + [None]  # no callback = greyed-out info row
        active = sessions.list_sessions()
        items.append(rumps.MenuItem(f"Active sessions ({len(active)})"))
        for s in active:
            # shortcut: rumps keys items by title, so two sessions in the same folder+app show once
            items.append(rumps.MenuItem(f"    {s.name} - {s.app}", callback=lambda _, s=s: _open(s)))
        items += [None, rumps.MenuItem("Refresh", callback=self.refresh),
                  rumps.MenuItem("Quit", callback=rumps.quit_application)]
        self.menu = items


def main():
    App().run()
