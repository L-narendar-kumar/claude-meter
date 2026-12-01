# Builds "Claude Meter.app":  cd macos && python setup.py py2app
from setuptools import setup

setup(
    name="Claude Meter",
    app=["launcher.py"],
    options={"py2app": {
        "packages": ["claude_meter", "rumps", "psutil"],
        "plist": {"LSUIElement": True, "CFBundleIdentifier": "io.github.claude-meter"},  # menu bar only, no Dock icon
    }},
)
