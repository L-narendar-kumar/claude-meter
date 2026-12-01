# claude-meter

Shows your **Claude 5-hour usage limit** in the macOS menu bar (next to the battery icon) or the Ubuntu top bar. Click it to see:

- **5-hour limit**: percent used and when it resets
- **Weekly limit**: percent used and when it resets
- **Active sessions**: every running Claude Code session (by folder name and the app it runs in). Clicking one brings that app's window to the front, whether it's Terminal, iTerm2, VS Code, IntelliJ, Ptyxis or any other app.

```
 5h 23%  🔋
┌──────────────────────────────────────────────────────────────┐
│ 5-hour limit: 23% used - resets Tue 18:40 (in 2h 40m)        │
│ Weekly limit: 5% used - resets Mon 22:00 (in 6d 6h)          │
│──────────────────────────────────────────────────────────────│
│ Active sessions (2)                                          │
│     my-api - Visual Studio Code                              │
│     dotfiles - Terminal                                      │
│──────────────────────────────────────────────────────────────│
│ Refresh                                                      │
│ Quit                                                         │
└──────────────────────────────────────────────────────────────┘
```

Usage is fetched every 5 minutes (the endpoint rate-limits faster polling); sessions refresh every 60 seconds.

> **Unofficial.** This is a community project. It isn't affiliated with or endorsed by Anthropic. It reads the same undocumented usage endpoint that Claude Code's `/usage` command uses, so it could break if Anthropic changes that endpoint.

## Requirements

- [Claude Code](https://docs.claude.com/en/docs/claude-code) installed and logged in with a Claude subscription (Pro/Max). API-key logins don't have these limits.
- macOS 11 or later, or Ubuntu 22.04 or later (other GNOME/KDE distros with AppIndicator support should work too)
- Python 3.9 or later

## Install

### macOS

**Option A: prebuilt app.** Download `Claude-Meter-macOS.zip` from the latest [CI run](../../actions) artifacts, unzip it, and move `Claude Meter.app` to `/Applications`. The app is unsigned, so the first time you open it, right-click it and choose **Open**.

**Option B: from source.**
```bash
pipx install git+https://github.com/L-narendar-kumar/claude-meter
claude-meter
```

On first run, macOS asks for permission to read the `Claude Code-credentials` Keychain item. Click **Always Allow**.

To start it at login, add the app under **System Settings → General → Login Items**.

### Ubuntu

```bash
sudo apt install --no-install-recommends python3-gi gir1.2-ayatanaappindicator3-0.1 wmctrl pipx
pipx install --system-site-packages git+https://github.com/L-narendar-kumar/claude-meter
claude-meter &
```

`--no-install-recommends` stops pipx from pulling in about 40 packages you don't need, such as mkdocs and numpy. `--system-site-packages` lets the app use the system's GTK bindings. `wmctrl` is only used on X11 sessions, so you can leave it out on Wayland. On first run you may see a `libayatana-appindicator is deprecated` warning; it's harmless.

If you'd rather not install pipx, clone the repo, install `python3-psutil` with apt, and run `python3 -m claude_meter &` from the repo folder. Ubuntu enables the AppIndicator extension by default; on other GNOME distros, install the "AppIndicator and KStatusNotifierItem Support" extension.

To start it at login:
```bash
mkdir -p ~/.config/autostart
printf '[Desktop Entry]\nType=Application\nName=claude-meter\nExec=%s\n' "$(which claude-meter)" > ~/.config/autostart/claude-meter.desktop
```

## How it works

| What | How |
|---|---|
| Usage limits | Reads Claude Code's OAuth token (from the macOS Keychain, or `~/.claude/.credentials.json` on Linux) and calls `https://api.anthropic.com/api/oauth/usage`. The token is sent only to Anthropic and is never stored or logged. |
| Sessions | Finds running `claude` processes, then walks up each one's parent processes to the app that owns it. The session's name is the name of its working folder. |
| Focus (macOS) | `open -a <App>.app`. For editors such as VS Code, Cursor and JetBrains IDEs, it also passes the folder, so the right project window comes forward. |
| Focus (Ubuntu) | For editors, it runs their CLI with the folder (`code <folder>`, `idea <folder>`). Otherwise it uses `wmctrl` to activate the window the session belongs to. |

## Known limitations

- **Wayland (Ubuntu's default session):** Wayland doesn't let apps bring other apps' windows to the front. Editors still work through their CLI. For terminals, you get a notification instead. Log in with **"Ubuntu on Xorg"** if you want full focus support.
- **Expired login:** the app never refreshes the token itself, because that would mean rewriting Claude Code's credentials. If you haven't used Claude Code for a while, the meter shows `5h ?` until you open `claude` once.
- **Tabs:** focusing brings the app or window forward but doesn't pick a specific terminal tab. Sessions inside `tmux` or `screen` show up as `tmux`/`screen` and can't be focused.
- **Windows** isn't supported yet. PRs are welcome.

## Development

```bash
git clone https://github.com/L-narendar-kumar/claude-meter && cd claude-meter
python3 -m unittest -v        # tests
python3 -m claude_meter       # run the app
```

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
