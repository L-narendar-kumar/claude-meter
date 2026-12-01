import sys


def main():
    if sys.platform == "darwin":
        from claude_meter.app_macos import main as run
    elif sys.platform.startswith("linux"):
        from claude_meter.app_linux import main as run
    else:
        sys.exit("claude-meter supports macOS and Linux only")
    run()


if __name__ == "__main__":
    main()
