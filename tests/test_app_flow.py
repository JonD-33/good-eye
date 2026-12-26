"""Runs the app's main flow without a screen: pick photos, polish, cards, photo view, summary."""
import asyncio, os, types
import pytest
from test_engine import scene

ft = pytest.importorskip("flet")


class FakePage:
    def __init__(self):
        self.services, self.views, self.controls, self.overlay = [], [], [], []
    def add(self, *c): self.controls.extend(c)
    def update(self): pass
    def run_task(self, fn, *a): return asyncio.ensure_future(fn(*a))
    def show_dialog(self, d): self.dialogs = getattr(self, "dialogs", []) + [d]
    def pop_dialog(self):
        if getattr(self, "dialogs", None): self.dialogs.pop()



async def through_reveals(page, body):
    """Goes past the first-of-a-gem reveals and any milestone celebrations, the way a person taps on."""
    for _ in range(30):
        if page.views and page.views[-1].route == "/milestone":
            page.views[-1].controls[0].content.controls[-1].on_click(None)
            continue
        c = getattr(body, "content", None)
        first = getattr(c, "controls", None)
        if first and isinstance(first[0], ft.Text) and (str(first[0].value).startswith("Your first") or
                                                        first[0].value == "Secret rating found"):
            first[-1].on_click(None)
            continue
        break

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
        await body.content.controls[-2].on_click(None)         # Take a look
        await through_reveals(page, body)
        circ_col = body.content.controls[0]                     # the card circle
        stack = circ_col.controls[1].content
        assert len(circ_col.controls[2].controls) == 3          # near-same shots are kept too: 3 cards
        hint = body.content.controls[1]                         # first time: pointer to where tips turn off
        assert "Turn them off in Settings" in hint.content.controls[1].value
        hint.content.controls[3].on_click(None)                 # Got it
        from goodeye import collection as col_
        assert col_.load().settings.tips_hint_seen
        dots = circ_col.controls[2]
        assert [d.width for d in dots.controls] == [22, 10, 10] # card 1 in front
        circ = circ_col.controls[1].on_horizontal_drag_end.__self__
        await asyncio.sleep(1.5)                                # the cards fan out into the ring
        circ_col.controls[1].on_horizontal_drag_end(types.SimpleNamespace(primary_velocity=-800))  # swipe left
        assert [d.width for d in dots.controls] == [10, 22, 10]
        await asyncio.sleep(0.4)                                # the turn lands
        circ.boxes[circ.place_of(0)].on_click(None)             # tap the side card: it comes round
        assert [d.width for d in dots.controls] == [22, 10, 10]
        await asyncio.sleep(0.4)
        circ.boxes[circ.place_of(0)].on_click(None)             # tap the front card: full screen card
        assert len(page.views) == 1 and page.views[-1].route == "/card"
        card = page.views[-1].controls[1].controls[0]            # the card, drawn as one picture
        assert card.width and card.height and card.height > card.width   # an exact size: the whole card shows
        photo = card.controls[-1]                                # the tap area over the photo
        photo.on_click(None)                                    # tap the photo: the photo itself
        assert len(page.views) == 2 and page.views[-1].route == "/photo"
        viewer = page.views[-1].controls[1]                     # the photo, centred; holding it offers to share it
        viewer.content.on_long_press_start(None)
        assert "Share the photo" in str([r.content.controls[1].value for r in page.dialogs[-1].content.content.controls[1:3]])
        page.pop_dialog()
        page.views[-1].controls[0].content.controls[0].on_click(None)   # back to the card
        page.views[-1].controls[0].controls[0].on_click(None)   # back to the circle
        assert page.views == []
        # hold the front card and save it
        circ.boxes[circ.place_of(0)].on_long_press(None)
        sheet = page.dialogs[-1]
        rows = sheet.content.content.controls
        rows[1].on_click(None)                                  # Save to my collection
        assert col_.load().cards and len(col_.load().pending) == 2
        body.content.controls[-1].on_click(None)              # See the summary: asks about the 2 not saved
        ask = page.dialogs[-1]
        assert ask.title.value == "Delete these 2 cards?"
        ask.actions[0].on_click(None)                           # No, go back: still on the circle
        assert body.content.controls[0] is circ_col
        body.content.controls[-1].on_click(None)
        page.dialogs[-1].actions[1].on_click(None)              # Yes, delete
        after = body.content.controls
        assert after[1].value == "All set" and after[2].value == "You saved 1 of 3 cards"
        assert len(list((tmp_path / "Polished").iterdir())) == 1 and not col_.load().pending
        for i, title in ((1, "My collection"), (2, "Learn"), (3, "Settings")):
            page.navigation_bar.on_change(types.SimpleNamespace(control=types.SimpleNamespace(selected_index=i)))
            shown = body.content.content if isinstance(body.content, ft.GestureDetector) else body.content
            assert shown.controls[0].value == title
        # Learn: every tab opens, and tapping the picture hides and shows its guide
        page.navigation_bar.on_change(types.SimpleNamespace(control=types.SimpleNamespace(selected_index=2)))
        from goodeye import learn
        view = body.content
        row = view.content.controls[2]
        for n, t in enumerate(learn.TOPICS):
            row.controls[n].on_click(None)
            assert body.content is view and view.content.controls[2] is row   # the row isn't rebuilt, so it stays put
            col = view.content.controls
            assert col[5].value == t["title"] and col[3].content.src == f"learn/{t['key']}-guide.jpg"
            assert os.path.exists(os.path.join(os.path.dirname(app.__file__), "assets", col[3].content.src))
            col[3].on_click(None); assert col[3].content.src == f"learn/{t['key']}.jpg"
            col[3].on_click(None); assert col[3].content.src.endswith("-guide.jpg")
        # a swipe left anywhere goes to the next technique, a swipe right back again
        row.controls[0].on_click(None)
        view.on_horizontal_drag_end(types.SimpleNamespace(primary_velocity=-900))
        assert view.content.controls[5].value == learn.TOPICS[1]["title"]
        view.on_horizontal_drag_end(types.SimpleNamespace(primary_velocity=900))
        assert view.content.controls[5].value == learn.TOPICS[0]["title"]
        # card reveal off: a plain grid instead of cards
        from goodeye import collection
        st = collection.load(); st.settings.card_reveal = False; collection.save(st)
        page2 = FakePage(); await app.main(page2)
        b2 = page2.controls[0].content
        await b2.content.controls[-2].on_click(None)
        assert b2.content.controls[0].value.endswith("photos polished")
    asyncio.run(go())
    assert len(list((tmp_path / "Polished").iterdir())) == 4   # the saved card, and 3 new copies not saved yet
    from goodeye import collection
    st = collection.load(); assert len(st.pending) == 3
    collection.purge_pending(st)                                # next start clears them; the saved one stays
    assert len(list((tmp_path / "Polished").iterdir())) == 1
    assert all(p.exists() for p in map(__import__("pathlib").Path, paths))   # originals untouched


def test_circle_holds_the_whole_batch():
    """Every polished photo of the batch (up to 10) is on the ring, and each swipe moves exactly one card."""
    import types as t
    from circle import CardCircle
    from goodeye.collection import Settings
    for n in (2, 3, 5, 7, 10):
        cards = [t.SimpleNamespace(tier="Sapphire", stars=2, output=f"x{i}.jpg", source=t.SimpleNamespace(name=f"x{i}.jpg"),
                                   after=80, before=60, changes=[("Light", "brighter")], golden_hour=None, tip=None)
                 for i in range(n)]
        circ = CardCircle(FakePage(), cards, Settings(), {"Sapphire": "#5055EB"}, lambda p: None, lambda: None, width=400)
        assert len(circ.boxes) == 7 and len(circ.dots.controls) == n
        seen = []
        for _ in range(n):                       # swiping one way visits every card once, one card per swipe
            k = min(range(7), key=lambda k: abs(circ.offset(k)))
            assert circ.holds[k] == circ.front()            # the place in front shows the front card
            seen.append(circ.front())
            circ.turn(1)
        assert sorted(seen) == list(range(n)) and circ.front() == 0
        for _ in range(n):                       # and the other way too
            circ.turn(-1)
        assert circ.front() == 0
        on_show = [circ.holds[k] for k in range(7) if abs(round(circ.offset(k))) <= 1]
        assert len(on_show) == 3 and None not in on_show     # the front card and a card on each side


def test_big_pick_in_groups_of_ten(tmp_path, monkeypatch):
    """More than 10 photos: the first 10 show as a circle while the rest polish behind it."""
    import main as app
    paths = []
    for i in range(13):
        p = tmp_path / f"g{i}.jpg"; scene(sx=.2 + .045 * i, sy=.25 + .03 * (i % 5), tilt=i % 4).resize((240, 160)).save(p); paths.append(str(p))

    async def fake_pick(self, **kw):
        return [types.SimpleNamespace(path=x) for x in paths]
    monkeypatch.setattr(ft.FilePicker, "pick_files", fake_pick)
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("GOODEYE_SPLASH_SECONDS", "0")
    from goodeye import collection
    st = collection.load(); st.settings.blink_blur_check = False; collection.save(st)

    async def go():
        page = FakePage(); await app.main(page)
        body = page.controls[0].content
        await body.content.controls[-2].on_click(None)          # Take a look (picks 13)
        await through_reveals(page, body)
        col = body.content
        assert len(col.controls[0].controls[2].controls) == 10   # 10 cards on the first circle
        for _ in range(200):                                     # let the last 3 finish behind the circle
            await asyncio.sleep(0.05)
            if isinstance(col.controls[-2].content, ft.OutlinedButton):
                break
        nxt = col.controls[-2].content
        assert nxt.content == "See the next 3 cards"
        assert len(collection.load().pending) == 13 and not collection.load().cards   # waiting to be saved
        nxt.on_click(None)                                       # moving on asks about the 10 not saved
        assert page.dialogs[-1].title.value == "Delete these 10 cards?"
        page.dialogs[-1].actions[1].on_click(None)
        assert len(body.content.controls[0].controls[2].controls) == 3
        assert len(collection.load().pending) == 3
    asyncio.run(go())


def test_home_filter_preview_and_button_stay_put(tmp_path, monkeypatch):
    """Picking a look redraws the picked photos with it; the Polish button never leaves the screen."""
    import main as app
    paths = []
    for i in range(5):
        p = tmp_path / f"h{i}.jpg"; scene(sx=.3 + i * .05, sy=.3).save(p); paths.append(str(p))

    async def fake_pick(self, **kw):
        return [types.SimpleNamespace(path=x) for x in paths]
    monkeypatch.setattr(ft.FilePicker, "pick_files", fake_pick)
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("GOODEYE_SPLASH_SECONDS", "0")

    async def go():
        page = FakePage(); await app.main(page)
        home = page.controls[0].content.content
        scroll, button = home.controls[0], home.controls[-2]
        assert "Take a look" in button.content.controls[0].value and not scroll.controls[-1].visible is False
        choose = scroll.controls[1]
        await choose.on_click(None)
        bank, looks = scroll.controls[2], scroll.controls[7]
        assert len(bank.controls) == 5 and len(looks.controls) == 8          # all eight looks fit, 4 to a row
        before = bank.controls[0].content.src
        assert isinstance(looks.controls[1].content.controls[0].content.src, bytes)   # each look previews the photo
        looks.controls[3].on_click(None)                                     # Film
        await asyncio.sleep(0.5)
        assert bank.controls[0].content.src != before                       # the photos show the look
        widths = [c.border.top.width for c in looks.controls]
        assert len(set(widths)) == 1                                         # same border on every look
        assert home.controls[-2] is button                                  # still there
        first_chip = looks.controls[2].content.controls[0].content.src
        assert bank.controls[0].border.top.color != "transparent"           # the first photo starts selected
        bank.controls[2].on_click(None)                                      # tap the third photo
        await asyncio.sleep(0.5)
        assert bank.controls[2].border.top.color != "transparent" and bank.controls[0].border.top.color == "transparent"
        assert looks.controls[2].content.controls[0].content.src != first_chip   # the looks now show that photo
        # Good Eye Auto off: your own changes appear and show on the photos
        auto, panel = scroll.controls[3].content.controls[1], scroll.controls[4]
        assert not panel.visible
        auto.value = False; auto.on_change(None); await asyncio.sleep(0.5)
        assert panel.visible
        bright = panel.content.controls[2].controls[1]
        shown = bank.controls[2].content.src
        bright.value = 60; bright.on_change(types.SimpleNamespace(control=bright))
        await bright.on_change_end(types.SimpleNamespace(control=bright)); await asyncio.sleep(0.3)
        assert bank.controls[2].content.src != shown
        assert home.controls[-2] is button
    asyncio.run(go())


def test_app_bar_and_camera(tmp_path, monkeypatch):
    """The app bar shows your best score and card count; the camera adds each shot to your sights."""
    import io
    import main as app
    fc = pytest.importorskip("flet_camera")
    from PIL import Image
    buf = io.BytesIO(); scene(sx=.33, sy=.33).save(buf, "JPEG"); shot = buf.getvalue()

    async def cams(self):
        return [types.SimpleNamespace(lens_direction=fc.CameraLensDirection.BACK, name="back"),
                types.SimpleNamespace(lens_direction=fc.CameraLensDirection.FRONT, name="front")]
    opened = []
    async def init(self, desc, *a, **k): opened.append(desc.name)
    async def take(self): return shot
    monkeypatch.setattr(fc.Camera, "get_available_cameras", cams)
    monkeypatch.setattr(fc.Camera, "initialize", init)
    monkeypatch.setattr(fc.Camera, "take_picture", take)
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("GOODEYE_SPLASH_SECONDS", "0")

    async def go():
        page = FakePage(); page.platform = "android"
        await app.main(page)
        row = page.appbar.title.controls[0]
        logo, best, cards, camera = row.controls[0], row.controls[2], row.controls[3], row.controls[4]
        assert camera.visible and not best.visible and cards.content.controls[1].value == "0"
        camera.on_click(None); await asyncio.sleep(1.0)       # the camera settles before the first photo
        assert len(page.views) == 1
        view = page.views[-1]
        assert view.route == "/camera"
        bar = view.controls[1].content
        shutter = bar.controls[1]
        await shutter.on_click(None); await shutter.on_click(None)
        await asyncio.sleep(0.2)                                # each photo saves in the background
        assert bar.controls[0].content.value == "2 taken"        # the count on the left
        top = view.controls[0].controls
        sport = [c for c in top if isinstance(getattr(c, "content", None), ft.Container)][-1].content
        await sport.on_click(None); await asyncio.sleep(0.3)    # Sport mode: 10 more in a row
        assert bar.controls[0].content.value == "12 taken"
        left = [c for c in top if isinstance(getattr(c, "content", None), ft.Row)][-1].content
        timer, grid_btn = left.controls[1], left.controls[2]
        timer.on_click(None)                                     # the timer moves to 3 seconds and is remembered
        assert app.collection.load().settings.camera_timer == 3
        timer.on_click(None); timer.on_click(None)               # 10, then off
        assert app.collection.load().settings.camera_timer == 0
        grid_btn.on_click(None)
        assert app.collection.load().settings.camera_grid is True
        grid_btn.on_click(None)
        right = bar.controls[2].content                          # sound, camera switch and Done, bottom right
        sound, flip = right.controls[0], right.controls[1]
        was = app.collection.load().settings.shutter_sound
        sound.on_click(None)                                     # the shutter sound turns off, and is remembered
        assert app.collection.load().settings.shutter_sound is (not was)
        sound.on_click(None)
        assert bar.controls[0].content.value == "12 taken"
        assert flip.visible
        await flip.on_click(None); await flip.on_click(None)
        assert opened == ["back", "front", "back"]
        await right.controls[2].on_click(None)                   # Done, on the right
        assert page.views and page.views[-1].route == "/milestone"   # a first Sport mode burst: a milestone
        await through_reveals(page, page.controls[0].content)
        home = page.controls[0].content.content
        assert home.controls[0].controls[0].visible is False     # no count line once photos are picked
        assert page.views == []
        await home.controls[-2].on_click(None)                   # Take a look
        await through_reveals(page, page.controls[0].content)
        assert cards.content.controls[1].value == "0" and not best.visible   # nothing saved yet
        circ = page.controls[0].content.content.controls[0]
        stack = circ.controls[1].content
        front = [b for b in stack.controls if getattr(b, "key", "") == "card0"][0]
        front.on_long_press(None)
        page.dialogs[-1].content.content.controls[1].on_click(None)          # Save to my collection
        assert cards.content.controls[1].value == "1" and best.visible
        # share the card: the phone's share sheet gets a card picture
        sent = []
        async def fake_share(self, files, **kw): sent.append((files, kw)); return None
        monkeypatch.setattr(ft.Share, "share_files", fake_share)
        front.on_long_press(None)
        menu = page.dialogs[-1].content.content.controls
        assert menu[1].value == "Saved in your collection"
        menu[2].on_click(None)                                              # Share
        page.dialogs[-1].content.content.controls[2].on_click(None)         # Share the card
        for _ in range(40):
            await asyncio.sleep(0.05)
            if sent: break
        f = sent[0][0][0]
        assert f.name == "good-eye-card.jpg" and f.data[:2] == b"\xff\xd8"
        logo.on_click(None)                                                 # the emblem: back to the first screen
        assert page.dialogs[-1].title.value == "Delete these 1 card?" or "Delete these" in page.dialogs[-1].title.value
        page.dialogs[-1].actions[1].on_click(None)                           # Yes, delete
        assert page.controls[0].content.content is home
    asyncio.run(go())


def test_small_ring_turns_with_its_card_backs():
    """With 2 photos the ring still has 7 places; the card backs sit on it and move when it turns, and a swipe
    either way brings the other card round at once, never a run of card backs."""
    import types as t
    from circle import CardCircle
    from goodeye.collection import Settings
    for n in (2, 10):
        cards = [t.SimpleNamespace(tier="Sapphire", stars=2, output=f"x{i}.jpg", source=t.SimpleNamespace(name=f"x{i}.jpg"),
                                   after=80, before=60, changes=[], golden_hour=None, tip=None) for i in range(n)]
        circ = CardCircle(FakePage(), cards, Settings(), {"Sapphire": "#5055EB"}, lambda p: None, lambda: None, width=380)
        members = circ.boxes
        assert len(members) == 7
        if n == 2:
            assert sum(1 for c in circ.holds if c is None) == 4   # 2 cards (the other one on both sides), 4 backs
        before = [(round(b.left, 1), round(b.top, 1)) for b in members]
        circ.turn(-1); circ.layout()
        after = [(round(b.left, 1), round(b.top, 1)) for b in members]
        assert circ.front() == (n - 1) % n
        moved = [k for k in range(len(members)) if before[k] != after[k]]
        assert len(moved) == 7                             # every card and back moved round the ring
        # the two backs at the top sit mirror-image left and right of the middle
        z = sorted(members, key=lambda b: b.top)[:2]
        mid = [b.left + b.width / 2 for b in z]
        assert abs((mid[0] - circ.cx) + (mid[1] - circ.cx)) < 1
        # the front card is about half again as big as the side cards
        front = max(members, key=lambda b: b.height)
        side = sorted(members, key=lambda b: -b.height)[1]
        assert 1.45 < front.height / side.height < 1.55


def test_empty_collection_looks_finished(tmp_path, monkeypatch):
    """With no cards saved, the collection still shows every gem counter and a welcome, never a blank."""
    import main as app
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("GOODEYE_SPLASH_SECONDS", "0")

    async def go():
        page = FakePage(); await app.main(page)
        body = page.controls[0].content
        page.navigation_bar.on_change(types.SimpleNamespace(control=types.SimpleNamespace(selected_index=1)))
        col = body.content.controls
        assert col[0].value == "My collection"
        assert len(col[1].controls) == 6                         # Quartz to Masterpiece
        def texts(c):
            out = [getattr(c, "value", None)]
            for attr in ("content", "controls"):
                v = getattr(c, attr, None)
                for x in (v if isinstance(v, list) else [v]):
                    if x is not None and hasattr(x, "__dict__"):
                        out += texts(x)
            return [t for t in out if isinstance(t, str)]
        assert "Your collection is waiting" in texts(col[-1])
    asyncio.run(go())
