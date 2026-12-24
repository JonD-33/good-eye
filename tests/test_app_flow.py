"""Runs the app's main flow without a screen: pick photos, polish, cards, photo view, summary."""
import asyncio, types
import pytest
from test_engine import scene

ft = pytest.importorskip("flet")


class FakePage:
    def __init__(self):
        self.services, self.views, self.controls = [], [], []
    def add(self, *c): self.controls.extend(c)
    def update(self): pass


def test_main_flow(tmp_path, monkeypatch):
    import main as app
    paths = []
    for i, kw in enumerate([dict(sx=.62, sy=.3, tilt=3), dict(sx=.3, sy=.3), dict(sx=.3, sy=.3, blur=4)]):
        p = tmp_path / f"p{i}.jpg"; scene(**kw).save(p); paths.append(str(p))

    async def fake_pick(self, **kw):
        return [types.SimpleNamespace(path=x) for x in paths]
    monkeypatch.setattr(ft.FilePicker, "pick_files", fake_pick)
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("GOODEYE_SPLASH_SECONDS", "0")

    async def go():
        page = FakePage(); await app.main(page)
        body = page.controls[0].content
        await body.content.controls[-2].on_click(None)         # Polish photos
        reveal = body.content
        nav = reveal.controls[0]
        assert nav.controls[1].value == "1 of 2"                # the near-same blurry shot is left out
        card = reveal.controls[1].content.content
        card.content.controls[1].on_click(None)                 # tap the photo
        assert len(page.views) == 1
        nav.controls[2].on_click(None); nav.controls[2].on_click(None)
        assert body.content.controls[0].value == "Summary"
        for i, title in ((1, "My collection"), (2, "Settings")):
            page.navigation_bar.on_change(types.SimpleNamespace(control=types.SimpleNamespace(selected_index=i)))
            assert body.content.controls[0].value == title
        # card reveal off: a plain grid instead of cards
        from goodeye import collection
        st = collection.load(); st.settings.card_reveal = False; collection.save(st)
        page2 = FakePage(); await app.main(page2)
        b2 = page2.controls[0].content
        await b2.content.controls[-2].on_click(None)
        assert b2.content.controls[0].value.endswith("photos polished")
    asyncio.run(go())
    assert len(list((tmp_path / "Polished").iterdir())) == 2
