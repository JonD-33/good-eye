"""Runs the real Good Eye app in a web browser for the automatic screen check (see .github/workflows/screens.yml).
Photos come from tools/screen_photos. Not part of the phone or Windows apps."""
import base64, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT); sys.path.insert(0, str(ROOT))
os.environ.setdefault("GOODEYE_SPLASH_SECONDS", "0")
os.environ.setdefault("GOODEYE_DEMO_DIR", str(ROOT / "tools" / "screen_photos"))
os.environ.setdefault("FLET_APP_STORAGE_DATA", str(ROOT / "build" / "screen_data"))

import flet as ft
import circle
import main

_orig = circle.preview_of


def preview_bytes(path):
    """A browser can't read files from disk, so the check hands the card photos over as bytes."""
    p = _orig(path)
    try:
        return Path(p).read_bytes()
    except Exception:
        return p


circle.preview_of = preview_bytes
main.preview_of = preview_bytes

if __name__ == "__main__":
    ft.run(main.main, view=ft.AppView.WEB_BROWSER, port=8550, assets_dir="assets")
