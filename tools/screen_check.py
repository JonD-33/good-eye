"""Runs the real Good Eye app in a web browser for the automatic screen check (see .github/workflows/screens.yml).
Photos come from tools/screen_photos. Not part of the phone or Windows apps."""
import base64, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT); sys.path.insert(0, str(ROOT))
os.environ.setdefault("GOODEYE_SPLASH_SECONDS", "0")
os.environ.setdefault("GOODEYE_DEMO_DIR", str(ROOT / "tools" / "screen_photos"))
os.environ.setdefault("FLET_APP_STORAGE_DATA", str(ROOT / "build" / "screen_data"))
os.environ.setdefault("GOODEYE_DEMO_HOLD", "1")      # start on the first screen with the photos picked
os.environ.setdefault("GOODEYE_DEMO_MASTER", "1")    # and let the one-time boost make a Masterpiece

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
main.photo_src = lambda path: Path(path).read_bytes()   # the full-screen photo, handed over as bytes too

import logging
logging.basicConfig(level=logging.WARNING)
_tb_init = ft.TextButton.__init__


def _tb(self, *a, **kw):
    """Logs every text-button press, so the check shows whether a press reached the app."""
    fn = kw.get("on_click")
    if fn:
        label = a[0] if a else kw.get("content")
        def wrapped(e, fn=fn, label=label):
            print("pressed:", label, flush=True)
            try:
                return fn(e)
            except Exception as ex:
                import traceback; traceback.print_exc()
                raise
        kw["on_click"] = wrapped
    _tb_init(self, *a, **kw)


ft.TextButton.__init__ = _tb

if __name__ == "__main__":
    ft.run(main.main, view=ft.AppView.WEB_BROWSER, port=8550, assets_dir=str(ROOT / "assets"))
