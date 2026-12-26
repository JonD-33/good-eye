"""Good Eye app screens (Flet). Android first: everything fits a narrow phone."""
from __future__ import annotations
import asyncio
import math
import os
import flet as ft
from goodeye import session, filters, rarity, polish, collection
from circle import (CardCircle, tier_name, silver_frame, preview_of, card_bg, strip, card_face, glinting, ring_images,
                    card_picture, open_card_view, PEARL, ELITE_GLOW)
from goodeye import cardbacks
from goodeye import learn
from goodeye import milestones

BG = "#0B0C11"; PANEL = "#151720"; TXT = "#ECEEF5"; SUB = "#969CB2"
VIOLET = "#7C5CFF"; CYAN = "#26C6FA"
TIER_COLOR = {"Quartz": "#F5F5FA", "Sapphire": "#4FC3E8", "Emerald": "#19AF5F",
              "Ruby": "#F03250", "Diamond": "#FFFFFF", "Masterpiece": "#FFFFFF"}
GROUP = 10         # cards per circle; bigger picks are polished in groups of 10
MAX_PHOTOS = 50    # most photos in one pick
SECS_PER_PHOTO = 1.5   # rough phone estimate for the time note
GRAD = ft.LinearGradient(begin=ft.Alignment(-1, 0), end=ft.Alignment(1, 0), colors=[VIOLET, CYAN])


def _say_time(secs):
    secs = int(round(secs / 5) * 5) or 5
    return f"{secs} seconds" if secs < 90 else f"{round(secs / 60)} minutes"


def big_button(text, on_click, sub=None):
    body = [ft.Text(text, size=20, weight=ft.FontWeight.BOLD, color="white")]
    if sub:
        body.append(ft.Text(sub, size=12, color="white"))
    return ft.Container(ft.Column(body, spacing=2, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        gradient=GRAD, border_radius=40, padding=16, on_click=on_click,
                        alignment=ft.Alignment(0, 0))


def photo_src(path, longest=2048):
    """The polished photo for the full-screen view, as JPEG bytes (sharp on a phone screen, and they show the
    same on a phone, on Windows and in a browser). The path itself if it can't be read."""
    import io
    from PIL import Image, ImageOps
    try:
        with Image.open(str(path)) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((longest, longest))
            buf = io.BytesIO(); im.save(buf, "JPEG", quality=90)
            return buf.getvalue()
    except Exception:
        return str(path)


def stars(n):
    return ft.Row([ft.Icon(ft.Icons.STAR, color="white", size=16) for _ in range(n)], spacing=2)


async def main(page: ft.Page):
    page.title = "Good Eye"
    page.bgcolor = BG
    page.padding = 16
    page.theme_mode = ft.ThemeMode.DARK
    store = collection.load()
    if store.pending:                      # copies left unsaved last time are cleared now (originals untouched)
        collection.purge_pending(store); collection.save(store)
    state = {"paths": [], "opts": session.Options(), "cards": [], "i": 0, "news": {}}
    phone = str(getattr(page, "platform", "")).lower()
    is_phone = "android" in phone or "ios" in phone
    picker = ft.FilePicker()
    page.services.append(picker)
    sharer = ft.Share()                     # the phone's own share sheet (built into Flet)
    page.services.append(sharer)

    # ---------- home ----------
    count = ft.Text("Pick photos to take a look", size=22, weight=ft.FontWeight.BOLD, color=TXT)
    bank = ft.ResponsiveRow(spacing=6, run_spacing=6)            # the picked photos, shown with the chosen look
    auto_sw = ft.Switch(value=True, active_color=VIOLET)
    looks = list(filters.LOOKS)
    filter_row = ft.ResponsiveRow(spacing=8, run_spacing=8)      # every look fits: 4 to a row, no sideways scroll
    look_label = ft.Text("Look strength", color=SUB, size=13)
    filter_strength = ft.Slider(min=0, max=100, value=70, disabled=True, active_color=CYAN, expand=True)
    strength_row = ft.Row(spacing=8)                              # Subtle / Natural / Bold, same size whichever is on
    # manual changes, used when Good Eye Auto is off; they apply to every picked photo
    MANUAL = [("Brightness", "light", -100, 100, 0), ("Contrast", "contrast", -100, 100, 0),
              ("Highlights", "highlights", -100, 100, 0), ("Shadows", "shadows", -100, 100, 0),
              ("Whites", "whites", -100, 100, 0), ("Blacks", "blacks", -100, 100, 0),
              ("Sharpness", "sharpen", 0, 100, 0), ("Clarity", "clarity", -100, 100, 0),
              ("Vibrance", "vibrance", -100, 100, 0)]
    manual_vals = {a: d for _, a, _, _, d in MANUAL}

    def manual_settings():
        v = manual_vals
        return polish.Settings(manual=True, light=v["light"] / 100, contrast=1 + v["contrast"] / 250,
                               warmth=0.0, shadows=v["shadows"] / 100, highlights=v["highlights"] / 100,
                               whites=v["whites"] / 100, blacks=v["blacks"] / 100, sharpen=v["sharpen"] / 50,
                               clarity=v["clarity"] / 100, vibrance=v["vibrance"] / 100, straighten=True)

    def edited(t):
        """A small copy as it will come out: your manual changes (Auto off) and then the look."""
        if not auto_sw.value:
            t = polish.polish(t, manual_settings()).image
        return t
    thumbs = {"photos": [], "chips": {}, "sel": 0}               # small copies for the live previews; sel = photo the looks show

    def _jpeg(im):
        import io
        buf = io.BytesIO(); im.convert("RGB").save(buf, "JPEG", quality=82); return buf.getvalue()

    def chip(name):
        src = thumbs["chips"].get(name)
        pic = (ft.Image(src=src, fit=ft.BoxFit.COVER, border_radius=10, gapless_playback=True)
               if src else ft.Icon(ft.Icons.PHOTO_FILTER if name != filters.DEFAULT else ft.Icons.BLOCK, color=SUB))
        on = state["opts"].filter_name == name
        return ft.Container(
            ft.Column([ft.Container(pic, aspect_ratio=1, border_radius=10, bgcolor=PANEL,
                                    alignment=ft.Alignment(0, 0), clip_behavior=ft.ClipBehavior.HARD_EDGE),
                       ft.Text(name, color=TXT if on else SUB, size=12, text_align=ft.TextAlign.CENTER,
                               weight=ft.FontWeight.W_600 if on else None)],
                      spacing=4, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            col={"xs": 3}, data=name, padding=3, border_radius=13,
            border=ft.Border.all(3, CYAN if on else "transparent"),   # the border is always there, so nothing moves
            on_click=lambda e, n=name: choose_filter(n))

    def draw_chips():
        filter_row.controls = [chip(n) for n in looks]

    def draw_bank():
        name, k = state["opts"].filter_name, filter_strength.value / 100
        tiles = []
        for i, t in enumerate(thumbs["photos"]):
            t = edited(t)
            src = _jpeg(filters.apply(t, name, k)) if name != filters.DEFAULT else _jpeg(t)
            on = i == thumbs["sel"] and len(thumbs["photos"]) > 1
            tiles.append(ft.Container(ft.Image(src=src, fit=ft.BoxFit.COVER, gapless_playback=True),
                                      col={"xs": 3}, aspect_ratio=1, border_radius=12, padding=3,
                                      border=ft.Border.all(3, CYAN if on else "transparent"),
                                      clip_behavior=ft.ClipBehavior.HARD_EDGE, data=i,
                                      on_click=lambda e, i=i: select_photo(i)))
        bank.controls = tiles

    def make_chips():
        """Every look shown on the selected photo."""
        ts = thumbs["photos"]
        thumbs["chips"] = {}
        if not ts:
            return
        c = edited(ts[min(thumbs["sel"], len(ts) - 1)].copy()); c.thumbnail((160, 160))
        w, h = c.size; m = min(w, h)
        c = c.crop(((w - m) // 2, (h - m) // 2, (w - m) // 2 + m, (h - m) // 2 + m))
        thumbs["chips"] = {nm: _jpeg(filters.apply(c, nm, 0.7) if nm != filters.DEFAULT else c) for nm in looks}

    def select_photo(i):
        thumbs["sel"] = i

        def work():
            make_chips(); draw_bank(); draw_chips()

        async def go():
            await asyncio.to_thread(work)
            page.update()
        page.run_task(go)

    async def refresh_previews():
        await asyncio.to_thread(draw_bank)
        page.update()

    def choose_filter(name):
        state["opts"].filter_name = name
        filter_strength.disabled = name == filters.DEFAULT
        draw_chips()
        page.run_task(refresh_previews)

    async def strength_moved(e):
        state["opts"].filter_strength = filter_strength.value / 100
        await refresh_previews()

    filter_strength.on_change_end = strength_moved

    def choose_strength(v):
        state["strength"] = v
        draw_strength(); page.update()

    def draw_strength():
        cur = state.get("strength", "Natural")
        strength_row.controls = [
            ft.Container(ft.Text(v, color="white" if v == cur else TXT, weight=ft.FontWeight.W_600,
                                 text_align=ft.TextAlign.CENTER),
                         expand=1, height=44, alignment=ft.Alignment(0, 0), border_radius=22,
                         bgcolor=VIOLET if v == cur else PANEL,
                         border=ft.Border.all(1, VIOLET if v == cur else "#2A2E3E"),
                         on_click=lambda e, v=v: choose_strength(v))
            for v in ("Subtle", "Natural", "Bold")]

    draw_chips(); draw_strength()

    async def pick(e):
        files = await picker.pick_files(allow_multiple=True, file_type=ft.FilePickerFileType.IMAGE)
        if not files:
            return
        await add_paths([f.path for f in files if f.path])

    async def add_paths(chosen):
        """Puts these photos in your sights: the count line, the photos and the looks."""
        state["paths"] = chosen[:MAX_PHOTOS]
        n = len(state["paths"])
        # the photos speak for themselves, so the heading goes once they're picked
        count.visible = n == 0
        if len(chosen) > MAX_PHOTOS:
            count.value = f"Good Eye takes up to {MAX_PHOTOS} at a time, so it kept the first {MAX_PHOTOS}."
            count.size = 15; count.visible = True

        def load():
            from goodeye import photoio
            ts = []
            for p in state["paths"][:12]:
                try:
                    ts.append(photoio.open_small(p, 320))
                except Exception:
                    pass
            thumbs["photos"] = ts
            thumbs["sel"] = 0
            make_chips(); draw_bank(); draw_chips()

        await asyncio.to_thread(load)
        page.update()

    value_texts = {}

    def slider_row(label, attr, lo, hi, d):
        val = ft.Text(f"{d:+d}" if lo < 0 else f"{d}", color=TXT, size=13, width=40, text_align=ft.TextAlign.RIGHT)
        value_texts[attr] = val

        def moving(e):
            v = int(round(e.control.value)); manual_vals[attr] = v
            val.value = f"{v:+d}" if lo < 0 else f"{v}"
            try:
                val.update()
            except Exception:          # not on screen yet
                pass

        async def done(e):
            manual_vals[attr] = int(round(e.control.value))
            await refresh_all()
        sl = ft.Slider(min=lo, max=hi, value=d, divisions=hi - lo, active_color=VIOLET, expand=True,
                       on_change=moving, on_change_end=done, data=attr)
        return ft.Row([ft.Text(label, color=TXT, size=13, width=84), sl, val], spacing=4, height=40)

    async def refresh_all():
        def work():
            make_chips(); draw_bank(); draw_chips()
        await asyncio.to_thread(work)
        page.update()

    manual_rows = [slider_row(*m) for m in MANUAL]

    def reset_manual(e):
        for (_, a, lo, _, d), row in zip(MANUAL, manual_rows):
            manual_vals[a] = d; row.controls[1].value = d
            value_texts[a].value = f"{d:+d}" if lo < 0 else f"{d}"
        page.run_task(refresh_all)

    manual_panel = ft.Container(ft.Column([
        ft.Row([ft.Text("Your changes", size=17, weight=ft.FontWeight.W_600, color=TXT, expand=True),
                ft.TextButton("Reset", on_click=reset_manual)]),
        ft.Text("These go on every photo you picked. The photos above show them.", color=SUB, size=13),
        *manual_rows,
    ], spacing=2), bgcolor=PANEL, border_radius=20, padding=ft.Padding.only(left=16, right=8, top=8, bottom=8),
        visible=False)
    auto_sub = ft.Text("Picks the best settings for each photo", color=SUB, size=13)
    strength_title = ft.Text("Polish strength", color=TXT, size=15, weight=ft.FontWeight.W_600)

    def auto_changed(e):
        on = auto_sw.value
        manual_panel.visible = not on
        strength_title.visible = strength_row.visible = on
        auto_sub.value = "Picks the best settings for each photo" if on else "Off: you make the changes yourself below"
        page.run_task(refresh_all)

    auto_sw.on_change = auto_changed

    home_scroll = ft.Column(scroll=ft.ScrollMode.AUTO, spacing=14, expand=True, controls=[
        count,
        ft.OutlinedButton("Choose photos", icon=ft.Icons.PHOTO_LIBRARY, on_click=pick),
        bank,
        ft.Container(ft.Row([ft.Column([ft.Text("Good Eye Auto", size=18, weight=ft.FontWeight.BOLD, color=TXT),
                                        auto_sub], expand=True),
                             auto_sw]), bgcolor=PANEL, border_radius=20, padding=16,
                     border=ft.Border.all(2, VIOLET)),
        manual_panel,
        ft.Text("Filter look (optional)", size=17, weight=ft.FontWeight.W_600, color=TXT),
        ft.Text("Goes on top after the polish. Tap a photo above to see every look on it.", color=SUB, size=13),
        filter_row,
        ft.Row([look_label, filter_strength], spacing=8),
        strength_title,
        strength_row,
        ft.Container(height=8),
    ])
    # the Polish button sits under the scrolling part, so it's always on screen above the bottom bar
    home = ft.Column([home_scroll], spacing=10, expand=True)

    # ---------- working ----------
    ring = ft.ProgressRing(width=224, height=224, stroke_width=11, value=0, color=CYAN, bgcolor="#282C3C",
                           stroke_cap=ft.StrokeCap.ROUND)
    working_text = ft.Text("", color=SUB)
    # the puck spins inside the progress ring, with sparkles just outside it (assets/loading_puck.webp)
    spinner = ft.Stack([ft.Image(src="loading_puck.webp", width=360, height=360, gapless_playback=True),
                        ft.Container(ring, left=68, top=68)], width=360, height=360)
    working = ft.Column([ft.Container(height=40), spinner, ft.Text("Polishing", size=22, color=TXT), working_text],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=16)

    # ---------- reveal: the card circle ----------
    def open_photo(path, guides=None):
        """The photo full screen. With framing guides it opens with them on; a tap hides them to show the plain
        photo, and another tap brings them back."""
        from goodeye import guides as gd
        lined = photo_src(gd.guided_copy(path, guides)) if guides else None
        plain = photo_src(path)
        img = ft.Image(src=lined or plain, fit=ft.BoxFit.CONTAIN, gapless_playback=True)
        hint = ft.Text("Tap to hide the guide, hold to share" if lined else "Hold the photo to share it", color=SUB,
                       size=13)
        on = {"v": True}

        def flip(e):
            if not lined:
                return
            on["v"] = not on["v"]
            img.src = lined if on["v"] else plain
            hint.value = "Tap to hide the guide, hold to share" if on["v"] else "Tap to show the guide, hold to share"
            page.update()
        def photo_menu(e):
            """Holding the photo: share it on its own, or save it to the phone."""
            def close():
                try:
                    page.pop_dialog()
                except Exception:
                    pass

            def row(icon, color, label, fn):
                return ft.Container(ft.Row([ft.Icon(icon, color=color), ft.Text(label, color=TXT, size=16,
                                                                                 weight=ft.FontWeight.W_600)],
                                           spacing=14), bgcolor=PANEL, border_radius=16, padding=16, on_click=fn)
            page.show_dialog(ft.BottomSheet(ft.Container(ft.Column([
                ft.Text("This photo", color=TXT, size=18, weight=ft.FontWeight.BOLD),
                row(ft.Icons.SHARE, VIOLET, "Share the photo", lambda e: (close(), page.run_task(share_photo, path))),
                row(ft.Icons.DOWNLOAD, CYAN, "Save to my phone", lambda e: (close(), page.run_task(save_to_phone, path))),
                ft.Text("Just the polished photo, without the card or its guide lines.", color=SUB, size=12)],
                spacing=10, tight=True), padding=20), bgcolor="#1A1C28", show_drag_handle=True))

        W = page.width if isinstance(getattr(page, "width", None), (int, float)) and page.width else 400
        H = page.height if isinstance(getattr(page, "height", None), (int, float)) and page.height else 800
        box = ft.Container(img, width=W, height=max(200, H - 70), alignment=ft.Alignment(0, 0))   # centred
        page.views.append(ft.View(route="/photo", bgcolor="black", padding=0, controls=[
            ft.Container(ft.Row([ft.TextButton("‹ Back to card", on_click=lambda e: close_photo()), hint],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN), padding=ft.Padding.symmetric(horizontal=8)),
            ft.InteractiveViewer(ft.GestureDetector(content=box, on_tap=flip, on_long_press_start=photo_menu),
                                 expand=True, max_scale=6)]))
        page.update()

    def close_photo():
        if page.views:
            page.views.pop(); page.update()

    def tips_hint():
        """A one-time pointer to the Settings tab, where shooting tips can be turned off."""
        box = ft.Container(padding=ft.Padding.symmetric(vertical=2, horizontal=12), bgcolor="#262036",
                           border=ft.Border.all(1, "#7C5CFF"), border_radius=14)

        def got_it(e):
            store.settings.tips_hint_seen = True; collection.save(store)
            box.visible = False; page.update()
        box.content = ft.Row([
            ft.Icon(ft.Icons.LIGHTBULB, color="#FFC440", size=18),
            ft.Text("Tips are on. Turn them off in Settings, down here.", color=TXT, size=12, expand=True),
            ft.Icon(ft.Icons.SOUTH_EAST, color="#7C5CFF", size=18),
            ft.TextButton("Got it", on_click=got_it)], spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER)
        return box

    def show_circle(k=0):
        state["group_i"] = k
        groups = state.get("groups") or [state["cards"]]
        cards = [c for c in groups[k] if c.skipped is None and not c.deleted]
        if not cards:
            if k + 1 < len(groups):
                show_circle(k + 1); return
            show(summary_view()); return
        st = store.settings
        hint = st.shooting_tips and not st.tips_hint_seen and any(getattr(c, "tip", None) for c in cards)
        # room left for the circle itself: the screen less the top bar, tabs, Summary button, headings and hint
        ph = page.height if isinstance(getattr(page, "height", None), (int, float)) and page.height else None
        more = len(state.get("groups", [])) > 1 or state.get("waiting", 0) > 0   # a line or button for the next cards
        room = (ph - 380 - (46 if hint else 0) - (60 if more else 0)) if ph else None
        pw = page.width if isinstance(getattr(page, "width", None), (int, float)) and page.width else 400
        circ = CardCircle(page, cards, store.settings, TIER_COLOR, open_photo, lambda: show(summary_view()),
                          on_hold=on_hold, height=room, width=pw - 32)   # the room inside the side margins
        state["circle"] = circ; state["onscreen"] = cards
        refresh_status()
        parts = [circ.view, status_box,
                 big_button("See the summary", lambda e: leave_then(lambda: show(summary_view())))]
        if hint:
            parts.insert(1, tips_hint())                # one time only: where to turn tips off
        circ.view.expand = False                         # each part keeps its own room, so nothing sits on another,
        col = ft.Column(parts, expand=True, scroll=ft.ScrollMode.AUTO, spacing=8)   # and a small screen scrolls
        show(col, ring=True)
        circ.is_shown = lambda: body.content is col     # the sparkles stop once you leave the circle
        circ.start()

    # ---------- summary ----------
    def summary_view():
        """The clean screen after the cards: what you saved, your best one, and the way back."""
        allc = [c for c in state["cards"] if c.skipped is None]
        saved = [c for c in allc if c.kept and not c.deleted]
        gone = sum(1 for c in allc if c.deleted)
        best = max(saved, key=lambda c: c.after, default=None)

        def tile(label, value, color=TXT, grow=1):
            top = value if isinstance(value, ft.Control) else ft.Text(value, size=26, weight=ft.FontWeight.BOLD,
                                                                       color=color, text_align=ft.TextAlign.CENTER)
            return ft.Container(ft.Column([ft.Container(top, height=34, alignment=ft.Alignment(0, 0)),
                                           ft.Text(label, size=12, color=SUB, text_align=ft.TextAlign.CENTER)],
                                          spacing=2, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                                bgcolor=PANEL, border_radius=18, padding=12, expand=grow)
        tiles = [tile("saved", str(len(saved)))]
        if best:
            name = (tier_name(best.tier, TIER_COLOR[best.tier], 19) if store.settings.rarities   # the card's own colours
                    else ft.Text("Your photo", size=19, weight=ft.FontWeight.BOLD, color=TXT))
            tiles += [tile("best card", name, grow=2), tile("top score", str(best.after), "#FFC440")]
        hero = []
        if best:
            col = TIER_COLOR[best.tier] if store.settings.rarities else VIOLET
            hero = [ft.Container(ft.Image(src=preview_of(best.output), fit=ft.BoxFit.FIT_WIDTH),   # the whole photo
                                 border=ft.Border.all(4, col), clip_behavior=ft.ClipBehavior.HARD_EDGE,
                                 on_click=lambda e: open_photo(best.output),
                                 shadow=ft.BoxShadow(blur_radius=40, color=ft.Colors.with_opacity(0.35, col)))]
        lines = []
        if gone:
            lines.append(f"{gone} card{'s' if gone != 1 else ''} you didn't save {'were' if gone != 1 else 'was'} "
                         "deleted. Your original photos are untouched.")
        else:
            lines.append("Your original photos are untouched.")
        extra = []
        k = state.get("group_i", 0)
        if k + 1 < len(state.get("groups", [])):
            n = len([c for c in state["groups"][k + 1] if not c.deleted])
            extra.append(ft.OutlinedButton("See the next card" if n == 1 else f"See the next {n} cards", icon=ft.Icons.STYLE,
                                           on_click=lambda e: run_reveals(lambda: show_circle(k + 1))))
        elif state.get("waiting", 0) > 0:
            lines.append("Your other photos are still being polished.")

        def back(e):
            state["paths"] = []; count.value = "Pick photos to take a look"; count.visible = True; count.size = 22
            thumbs["photos"] = []; thumbs["chips"] = {}; bank.controls = []; draw_chips()
            go_tab(0)
        return ft.Column([
            ft.Container(height=8),
            ft.Text("All set" if saved else "All done", size=30, weight=ft.FontWeight.BOLD, color=TXT,
                    text_align=ft.TextAlign.CENTER),
            ft.Text(f"You saved {len(saved)} of {len(allc)} card{'s' if len(allc) != 1 else ''}", color=SUB,
                    text_align=ft.TextAlign.CENTER),
            *hero,
            ft.Row(tiles, spacing=8),
            *[ft.Text(f"Milestone: {u}", color="#FFC440", weight=ft.FontWeight.BOLD)
              for u in state["news"].get("milestones", []) if store.settings.rarities],
            *[ft.Text(t, color=SUB, size=13, text_align=ft.TextAlign.CENTER) for t in lines],
            *extra,
            big_button("Back to Take a look", back),
            ft.TextButton("Open my collection", on_click=lambda e: go_tab(1)),
        ], spacing=14, expand=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, scroll=ft.ScrollMode.AUTO)

    # ---------- flow ----------
    body = ft.Container(expand=True)

    def show(ctrl, ring=False):
        while len(page.views) > 1:                 # moving to another screen closes an open card or photo
            page.views.pop()
        # every screen sits on the card circle's deep indigo-purple glow; the page around it takes the glow's edge colour
        page.bgcolor = "#15122F"
        body.gradient = ft.RadialGradient(center=ft.Alignment(0, -0.1), radius=0.85,
                                          colors=["#35246E", "#211A50", "#15122F"], stops=[0.0, 0.5, 1.0])
        body.content = ctrl; page.update()

    async def start(e):
        if not state["paths"]:
            await pick(e)
            if not state["paths"]:
                return
        o = state["opts"]; o.auto = auto_sw.value
        st = store.settings
        o.blink_blur_check, o.golden_hour_check = st.blink_blur_check, st.golden_hour_check
        o.home_lat, o.home_lon = st.home_lat, st.home_lon
        o.settings = (polish.Settings(strength=state.get("strength", "Natural")) if auto_sw.value
                      else manual_settings())
        o.filter_strength = filter_strength.value / 100
        show(working)
        loop = asyncio.get_running_loop()

        prog_state = {"done": 0, "n": max(1, min(GROUP, len(state["paths"]))), "since": loop.time(), "run": True}
        ring.value = 0; working_text.value = f"0 of {prog_state['n']}"

        def prog(i, n, card):
            prog_state.update(done=i, n=n, since=loop.time())
            working_text.value = f"{i} of {n}"

        async def glide():
            """The ring follows the real progress, easing smoothly instead of jumping a step per photo. When the
            photos are done, it always finishes its clockwise lap round the puck, quickly, before the next screen."""
            while True:
                if not prog_state["run"]:
                    v = ring.value or 0
                    if v >= 0.999:
                        break
                    ring.value = min(1.0, v + max(0.06, (1 - v) * 0.35))   # a quick finish, about a quarter second
                    try:
                        page.update()
                    except Exception:
                        return
                    await asyncio.sleep(1 / 60)
                    continue
                n, done = prog_state["n"], prog_state["done"]
                inside = min(1.0, (loop.time() - prog_state["since"]) / SECS_PER_PHOTO) * 0.85 if done < n else 0
                goal = min(1.0, (done + inside) / n)
                ring.value = (ring.value or 0) + (goal - (ring.value or 0)) * 0.18
                try:
                    page.update()
                except Exception:
                    return
                await asyncio.sleep(1 / 30)
        glider = asyncio.create_task(glide())
        paths = state["paths"]
        chunks = [paths[k:k + GROUP] for k in range(0, len(paths), GROUP)]
        state["groups"] = []; state["cards"] = []; state["news"] = {"unlocked": []}
        state["waiting"] = len(chunks) - 1
        try:
            first = await asyncio.to_thread(session.run, chunks[0], o, prog)
        finally:
            prog_state["run"] = False
            await glider
        add_group(first)
        await asyncio.to_thread(ring_images, first, store.settings)     # the circle's card pictures
        state["i"] = 0
        if len(chunks) > 1:
            state["bg"] = asyncio.create_task(polish_rest(chunks[1:], o))
        if not store.settings.card_reveal:
            show(plain_view()); return
        run_reveals(lambda: show_circle(0))      # a first card of a gem, and any milestones, come first

    def add_group(cards):
        """New cards wait as not saved; holding a card saves or deletes it."""
        collection.good_eye_boost(store, cards)          # once per install, a nudge for a good photo in the first 20
        if os.environ.get("GOODEYE_DEMO_MASTER") and not any(c.tier == rarity.SECRET for c in cards) and cards:
            best = max(cards, key=lambda c: c.after)    # only for the automatic screen check: show a Masterpiece
            lift = rarity.FLOOR["Masterpiece"] - best.after
            if lift > 0:
                best.parts = [(lift, collection.GOOD_EYE)] + list(best.parts or [])
                best.after = rarity.FLOOR["Masterpiece"]; best.tier = rarity.SECRET; best.stars = 6
        state["groups"].append(cards); state["cards"].extend(cards)
        collection.add_pending(store, cards)
        firsts = milestones.note_graded(store, cards)    # gems got for the first time ever: one reveal each
        if store.settings.rarities:
            state.setdefault("reveal_q", []).extend(firsts)
        if any(c.tier == rarity.SECRET for c in cards) and not store.seen_secret:
            store.seen_secret = True; state["news"]["first_masterpiece"] = True
        if store.settings.rarities:
            state.setdefault("milestone_q", []).extend(milestones.check(store))
        collection.save(store)

    # ---------- hold a card: save or delete ----------
    def save_card(c):
        news = collection.keep(store, c); c.kept = True
        state["news"]["unlocked"] = state["news"].get("unlocked", []) + news.get("unlocked", [])
        new = milestones.check(store) if store.settings.rarities else []
        state["news"]["milestones"] = state["news"].get("milestones", []) + [t for t, _ in new]
        collection.save(store); refresh_bar()
        if new:
            celebrate(new)                              # 10 Rubies saved, and so on: celebrated right away

    def delete_card(c):
        collection.delete_copy(store, c.output); c.deleted = True
        collection.save(store); refresh_bar()

    async def save_to_phone(path):
        data = open(path, "rb").read()
        name = os.path.basename(str(path))
        try:
            where = await picker.save_file(dialog_title="Save to your phone", file_name=name,
                                           src_bytes=data, allowed_extensions=["jpg"])
            if where and not is_phone and not os.path.exists(where):     # desktop: we write the file
                with open(where, "wb") as f:
                    f.write(data)
        except Exception:
            pass

    async def share_photo(path):
        try:
            await sharer.share_files([ft.ShareFile.from_path(str(path))], text="Polished with Good Eye")
        except Exception:
            pass

    async def share_card(path, tier, score, before=None, parts=None, changes=None, minus=None):
        from goodeye import cardimage
        icon = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "icon.png")
        data = await asyncio.to_thread(cardimage.render_jpeg, str(path), tier, score, before, icon,
                                       back=store.settings.card_back, parts=parts,
                                       changes=changes, minus=minus)
        try:
            await sharer.share_files([ft.ShareFile.from_bytes(data, mime_type="image/jpeg", name="good-eye-card.jpg")],
                                     text=f"My {tier} card, score {score}, from Good Eye")
        except Exception:
            pass

    def share_menu(path, tier, score, before=None, parts=None, changes=None, minus=None):
        def close():
            try:
                page.pop_dialog()
            except Exception:
                pass

        def pick(fn, *a):
            close(); page.run_task(fn, *a)

        def row(icon, label, sub, fn):
            return ft.Container(ft.Row([ft.Icon(icon, color=CYAN),
                                        ft.Column([ft.Text(label, color=TXT, size=16, weight=ft.FontWeight.W_600),
                                                   ft.Text(sub, color=SUB, size=12)], spacing=2, expand=True)],
                                       spacing=14), bgcolor=PANEL, border_radius=16, padding=16, on_click=fn)
        page.show_dialog(ft.BottomSheet(ft.Container(ft.Column([
            ft.Text("Share", color=TXT, size=18, weight=ft.FontWeight.BOLD),
            row(ft.Icons.IMAGE, "Share the photo", "Just the polished photo",
                lambda e: pick(share_photo, path)),
            row(ft.Icons.STYLE, "Share the card", "The photo as its card, with tier, stars and score",
                lambda e: pick(share_card, path, tier, score, before, parts, changes, minus)),
        ], spacing=10, tight=True), padding=20), bgcolor="#1A1C28", show_drag_handle=True))

    def card_menu(c, i=None, in_collection=False, after=None):
        """The sheet that slides up when you hold a card."""
        def close():
            try:
                page.pop_dialog()
            except Exception:
                pass

        def do_save(e):
            close(); save_card(c)
            (after or (lambda: None))("saved")

        def do_phone(e):
            close(); page.run_task(save_to_phone, c.output if hasattr(c, "output") else c["path"])

        def do_delete(e):
            close()
            n_conf = ft.AlertDialog(
                bgcolor="#1C1E2C", title=ft.Text("Delete this card?", color=TXT),
                content=ft.Text("Only Good Eye's polished copy goes. Your original photo stays.", color=SUB),
                actions=[ft.TextButton("No", on_click=lambda e: close()),
                         ft.TextButton("Yes, delete it", style=ft.ButtonStyle(color="#F0465A"),
                                       on_click=lambda e: (close(), finish_delete()))])
            page.show_dialog(n_conf)

        def finish_delete():
            if in_collection:
                collection.delete_copy(store, c["path"]); collection.save(store); refresh_bar()
            else:
                delete_card(c)
            (after or (lambda: None))("deleted")

        tier = c["tier"] if in_collection else c.tier
        score = c["score"] if in_collection else c.after
        kept = in_collection or c.kept
        def row(icon, color, label, fn, text_color=TXT):
            return ft.Container(ft.Row([ft.Icon(icon, color=color), ft.Text(label, color=text_color, size=16,
                                                                             weight=ft.FontWeight.W_600)], spacing=14),
                                bgcolor=PANEL, border_radius=16, padding=16, on_click=fn)
        rows = []
        if not kept:
            rows.append(row(ft.Icons.CHECK, "#3CD282", "Save to my collection", do_save))
        else:
            rows.append(ft.Text("Saved in your collection", color="#3CD282", size=14))
        path = c["path"] if in_collection else c.output
        before = None if in_collection else c.before
        parts = c.get("parts") if in_collection else getattr(c, "parts", None)
        changes = c.get("changes") if in_collection else getattr(c, "changes", None)
        minus = c.get("minus") if in_collection else getattr(c, "minus", None)

        def do_share(e):
            close(); share_menu(path, tier, score, before, parts, changes, minus)
        rows += [row(ft.Icons.SHARE, VIOLET, "Share", do_share),
                 row(ft.Icons.DOWNLOAD, CYAN, "Save to my phone", do_phone),
                 row(ft.Icons.CLOSE, "#F0465A", "Delete this card", do_delete, "#F0465A"),
                 ft.Text("Deleting removes only the polished copy. Your original stays.", color=SUB, size=12)]
        sheet = ft.BottomSheet(ft.Container(ft.Column([
            ft.Text(f"{tier} card, score {score}", color=TXT, size=18, weight=ft.FontWeight.BOLD), *rows],
            spacing=10, tight=True), padding=20), bgcolor="#1A1C28", show_drag_handle=True)
        page.show_dialog(sheet)
        return sheet

    def on_hold(c, i):
        circ = state.get("circle")

        def after(what):
            if what == "saved" and circ:
                circ.refresh_card(i)
            elif what == "deleted":
                show_circle(state.get("group_i", 0))
        card_menu(c, i, after=after)

    def leave_then(go, back_tab=0):
        """Leaving the cards: ask before deleting the ones that weren't saved."""
        unsaved = [c for c in state.get("onscreen", []) if not c.kept and not c.deleted]
        if not unsaved:
            state["onscreen"] = []; go(); return
        n = len(unsaved)

        def close():
            try:
                page.pop_dialog()
            except Exception:
                pass

        def yes(e):
            close()
            for c in unsaved:
                delete_card(c)
            state["onscreen"] = []
            go()

        def no(e):
            close()
            nav_bar.selected_index = back_tab
            page.update()

        page.show_dialog(ft.AlertDialog(
            bgcolor="#1C1E2C",
            title=ft.Text(f"Delete these {n} card{'s' if n != 1 else ''}?", color=TXT),
            content=ft.Text(f"You didn't save {'this card' if n == 1 else f'these {n} cards'}. Your original photos "
                            "stay untouched, and saved cards stay in your collection.", color=SUB),
            actions=[ft.TextButton("No, go back", on_click=no),
                     ft.TextButton("Yes, delete", style=ft.ButtonStyle(color="#F0465A"), on_click=yes)]))

    async def polish_rest(chunks, o):
        """The groups after the first, polished one by one while the first circle is on screen."""
        loop = asyncio.get_running_loop()
        for chunk in chunks:
            def prog(i, n, card, n_=len(chunk)):
                state["bg_progress"] = (i, n_)
                loop.call_soon_threadsafe(refresh_status)
            cards = await asyncio.to_thread(session.run, chunk, o, prog)
            add_group(cards)
            await asyncio.to_thread(ring_images, cards, store.settings)
            state["waiting"] -= 1; state["bg_progress"] = None
            refresh_status()

    status_box = ft.Container()

    def refresh_status():
        """The line under the circle about the next group: still polishing, or ready to open."""
        k = state.get("group_i", 0)
        ready = len(state.get("groups", []))
        if k + 1 < ready:
            n = len([c for c in state["groups"][k + 1] if c.skipped is None])
            status_box.content = ft.OutlinedButton("See the next card" if n == 1 else f"See the next {n} cards",
                                                   icon=ft.Icons.STYLE,
                                                   on_click=lambda e: leave_then(lambda: run_reveals(lambda: show_circle(k + 1))))
        elif state.get("waiting", 0) > 0:
            i, n = state.get("bg_progress") or (0, GROUP)
            status_box.content = ft.Row([ft.ProgressRing(width=16, height=16, stroke_width=2, color=CYAN),
                                         ft.Text(f"Polishing your next photos, {i} of {n}", color=SUB, size=13)],
                                        alignment=ft.MainAxisAlignment.CENTER, spacing=8)
        else:
            status_box.content = None
        try:
            page.update()
        except Exception:
            pass

    def plain_view():
        done = [c for c in state["cards"] if c.skipped is None and not c.deleted]
        state["onscreen"] = done
        grid = ft.GridView(runs_count=3, spacing=6, run_spacing=6, expand=True, controls=[
            ft.Container(ft.Image(src=preview_of(c.output), fit=ft.BoxFit.COVER),
                         border=ft.Border.all(3, "#3CD282") if c.kept else None,
                         on_click=lambda e, p=c.output: open_photo(p),
                         on_long_press=lambda e, c=c: card_menu(c, after=lambda w: show(plain_view())))
            for c in done])
        return ft.Column([ft.Text(f"{len(done)} photos polished", size=22, weight=ft.FontWeight.BOLD, color=TXT),
                          ft.Text("Hold a photo to save or delete it. Photos you don't save are deleted when "
                                  "you leave. Your originals stay.", color="#FFC440", size=13),
                          grid, big_button("See the summary", lambda e: leave_then(lambda: show(summary_view())))],
                         expand=True)

    def burst_behind(width, height, size):
        """Light rays spreading out from the middle, turning slowly: the special-moment background."""
        rays = ft.Container(ft.Image(src="ring/burst.webp", width=size, height=size, fit=ft.BoxFit.CONTAIN),
                            width=size, height=size, left=(width - size) / 2, top=(height - size) / 2,
                            rotate=ft.Rotate(0), ignore_interactions=True,
                            animate_rotation=ft.Animation(6000, ft.AnimationCurve.LINEAR))

        async def spin():
            turn = 0.0
            for _ in range(300):                  # stops once the screen is gone (update fails)
                turn += math.pi / 4
                rays.rotate = ft.Rotate(turn)
                try:
                    rays.update()
                except Exception:
                    return
                await asyncio.sleep(6)
        try:
            page.run_task(spin)
        except Exception:
            pass
        return rays

    def reveal_view(best, then, last=True):
        """The first card you ever get of a gem: the card itself, big, on the light burst, all on one screen
        with no scrolling. The card says the gem and its stars, so there's no big title above it. You move on
        when you're ready: there's no timer (FJ, Dec 26)."""
        W = page.width if isinstance(getattr(page, "width", None), (int, float)) and page.width else 400
        ph = page.height if isinstance(getattr(page, "height", None), (int, float)) and page.height else 800
        # the card takes what's left once the top bar, the tabs, the line above, the hint and the button have room
        w = max(180, min(min(W, 520) - 48, (ph - 400) / 1.5))
        first = "Secret rating found" if best.tier == rarity.SECRET else f"Your first {best.tier}"
        parts = [ft.Text(first, color="#E1D7FF", size=16, weight=ft.FontWeight.W_600,
                         text_align=ft.TextAlign.CENTER)]

        def open_whole(e, b=best):              # the card opens on its own, close up; its photo opens full screen
            page.views.append(open_card_view(page, b, store.settings, open_photo, close_photo, "‹ Back"))
            page.update()
        try:
            pic = card_picture(best, store.settings, w, aspect=1.5, hint=False,
                               on_photo=lambda e, b=best: open_photo(b.output, getattr(b, "guides", None)),
                               on_card=open_whole)
            hpic = pic.height
            box_w = min(W, 520) - 32
            glow = "#668C5CFF" if best.tier != rarity.SECRET else "#998C6CFF"
            card_box = ft.Container(pic, left=(box_w - w) / 2, top=10, scale=0.6, opacity=0,
                                    animate_scale=ft.Animation(700, ft.AnimationCurve.EASE_OUT_BACK),
                                    animate_opacity=ft.Animation(400, ft.AnimationCurve.EASE_OUT),
                                    shadow=ft.BoxShadow(blur_radius=60, spread_radius=6, color=glow))
            parts.append(ft.Stack([burst_behind(box_w, hpic + 20, w * 1.9), card_box], width=box_w,
                                  height=hpic + 20, clip_behavior=ft.ClipBehavior.NONE))

            async def pop_in():                  # the card pops in on the light
                await asyncio.sleep(0.08)
                card_box.scale = 1; card_box.opacity = 1
                try:
                    card_box.update()
                except Exception:
                    pass
            try:
                page.run_task(pop_in)
            except Exception:
                card_box.scale = 1; card_box.opacity = 1
            parts.append(ft.Text("Tap the photo to see it, or the card to open it", color=SUB, size=12,
                                 text_align=ft.TextAlign.CENTER))
        except Exception:
            pass
        parts.append(big_button("See your cards" if last else "Next", lambda e: then()))
        return ft.Column(parts, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=8, expand=True)

    def masterpiece_view():
        """Older name: the reveal of the best Masterpiece in these photos."""
        best = max((c for c in state["cards"] if c.tier == rarity.SECRET), key=lambda c: c.after, default=None)
        return reveal_view(best, lambda: show_circle(0)) if best else ft.Column([])

    def run_reveals(then):
        """Shows each waiting first-of-a-gem reveal in turn, then any milestones reached, then goes on."""
        q = state.setdefault("reveal_q", [])
        if q and store.settings.rarities and store.settings.card_reveal:
            c = q.pop(0)
            show(reveal_view(c, lambda: run_reveals(then), last=not q), ring=True)
            return
        q.clear()
        news = state.setdefault("milestone_q", [])
        if news:
            items = list(news); news.clear()
            celebrate(items, then)
            return
        then()

    def celebrate(items, then=None):
        """A milestone reached: the light burst, a medal popping in, its name, and a button to go on."""
        if not items:
            if then:
                then()
            return
        title, desc = items[0]
        rest = items[1:]
        W = page.width if isinstance(getattr(page, "width", None), (int, float)) and page.width else 400
        size = min(W, 520) * 1.2
        medal = ft.Container(ft.Icon(ft.Icons.EMOJI_EVENTS, color="#FFE08A", size=72), width=132, height=132,
                             border_radius=66, alignment=ft.Alignment(0, 0), scale=0.3, opacity=0,
                             gradient=ft.RadialGradient(colors=["#7C5CFF", "#3A1F8C"]),
                             border=ft.Border.all(4, "#FFD25A"),
                             shadow=[ft.BoxShadow(blur_radius=40, spread_radius=4, color="#B08C6CFF"),
                                     ft.BoxShadow(blur_radius=24, color="#80FFD25A")],
                             animate_scale=ft.Animation(800, ft.AnimationCurve.ELASTIC_OUT),
                             animate_opacity=ft.Animation(300, ft.AnimationCurve.EASE_OUT))
        heading = ft.Text("Milestone reached", size=16, color="#E1D7FF", weight=ft.FontWeight.W_600,
                          text_align=ft.TextAlign.CENTER, opacity=0,
                          animate_opacity=ft.Animation(500, ft.AnimationCurve.EASE_OUT))
        name = ft.Text(title, size=30, weight=ft.FontWeight.BOLD, color="white", text_align=ft.TextAlign.CENTER,
                       opacity=0, animate_opacity=ft.Animation(500, ft.AnimationCurve.EASE_OUT),
                       style=ft.TextStyle(shadow=[ft.BoxShadow(blur_radius=14, color="#B08C6CFF")]))
        what = ft.Text(desc, size=14, color=SUB, text_align=ft.TextAlign.CENTER, opacity=0,
                       animate_opacity=ft.Animation(500, ft.AnimationCurve.EASE_OUT))
        stage_h = size * 0.75
        stage = ft.Stack([burst_behind(min(W, 520) - 32, stage_h, size),
                          ft.Container(medal, left=(min(W, 520) - 32 - 132) / 2, top=(stage_h - 132) / 2)],
                         width=min(W, 520) - 32, height=stage_h, clip_behavior=ft.ClipBehavior.NONE)

        def go_on(e=None):
            if page.views and page.views[-1].route == "/milestone":
                page.views.pop(); page.update()
            if rest:
                celebrate(rest, then)
            elif then:
                then()
        label = "Next" if rest else "Nice!"
        page.views.append(ft.View(route="/milestone", bgcolor="#15122F", padding=16, controls=[
            ft.Container(ft.Column([ft.Container(height=20), heading, stage, name, what, ft.Container(height=8),
                                    big_button(label, go_on)],
                                   horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10),
                         expand=True, alignment=ft.Alignment(0, -0.6),
                         gradient=ft.RadialGradient(center=ft.Alignment(0, -0.2), radius=0.9,
                                                    colors=["#35246E", "#211A50", "#15122F"]))]))
        page.update()

        async def play():                         # the medal pops in on the light, then the words appear
            await asyncio.sleep(0.15)
            medal.scale = 1; medal.opacity = 1
            try:
                page.update()
            except Exception:
                return
            await asyncio.sleep(0.45)
            heading.opacity = name.opacity = 1
            await asyncio.sleep(0.2)
            what.opacity = 1
            try:
                page.update()
            except Exception:
                pass
        try:
            page.run_task(play)
        except Exception:
            medal.scale = medal.opacity = heading.opacity = name.opacity = what.opacity = 1

    def milestones_view():
        """Every milestone: the ones you've reached with their medal, the rest with how far along you are."""
        rows = []
        for title, desc, have, need, done in milestones.progress(store):
            rows.append(ft.Container(ft.Row([
                ft.Icon(ft.Icons.EMOJI_EVENTS if done else ft.Icons.LOCK_OUTLINE,
                        color="#FFC440" if done else "#5A5F78", size=26),
                ft.Column([ft.Text(title, color=TXT if done else SUB, weight=ft.FontWeight.BOLD, size=15),
                           ft.Text(desc if done or need == 1 else f"{have} of {need}", color=SUB, size=12)],
                          spacing=1, expand=True)], spacing=12),
                bgcolor="#1C183C" if done else PANEL, border_radius=12, padding=12,
                border=ft.Border.all(1, "#8C6EFF") if done else None))
        page.views.append(ft.View(route="/milestones", bgcolor="#15122F", padding=16, controls=[
            ft.TextButton("‹ Back", on_click=lambda e: close_photo()),
            ft.Text("Milestones", size=24, weight=ft.FontWeight.BOLD, color=TXT),
            ft.Column(rows, spacing=8, scroll=ft.ScrollMode.AUTO, expand=True)]))
        page.update()

    # ---------- collection ----------
    def collection_view():
        n = collection.counts(store)
        tiles = []
        for t in rarity.TIERS:                   # lowest to highest, left to right: Quartz first, Masterpiece last
            hidden = t == rarity.SECRET and n[t] == 0
            name = ft.Text("???" if hidden else t, size=10, color=SUB if hidden else TIER_COLOR[t], no_wrap=True,
                           overflow=ft.TextOverflow.VISIBLE)
            look = dict(bgcolor=PANEL)
            if t == "Diamond":                   # pearly letters and a faint glow, like the Diamond cards
                # (plain coloured letters with a glow: the shimmer paint broke this tile on a phone, Dec 26)
                name = ft.Text(t, size=10, weight=ft.FontWeight.BOLD, color="#E6F4FF", no_wrap=True,
                               overflow=ft.TextOverflow.VISIBLE,
                               style=ft.TextStyle(shadow=[ft.BoxShadow(blur_radius=6, color="#B3BEEAFF"),
                                                          ft.BoxShadow(blur_radius=3, color="#80FFC4E4")]))
                look = dict(bgcolor="#1C2236", border=ft.Border.all(1.2, "#9FD8F0"),
                            shadow=[ft.BoxShadow(blur_radius=12, spread_radius=0.5, color="#5ABEEAFF")])
            elif t == rarity.SECRET and not hidden:   # Masterpiece, once unlocked: its own strong violet-blue glow
                name = ft.Text(t, size=9, weight=ft.FontWeight.BOLD, color="white", no_wrap=True,
                               overflow=ft.TextOverflow.VISIBLE,
                               style=ft.TextStyle(shadow=[ft.BoxShadow(blur_radius=7, color=c)
                                                          for c in ELITE_GLOW["Masterpiece"]]))
                look = dict(gradient=ft.LinearGradient(begin=ft.Alignment(-1, -1), end=ft.Alignment(1, 1),
                                                       colors=["#3A1F8C", "#1E2A6E", "#3A1F8C"]),
                            border=ft.Border.all(1.5, "#B49CFF"),
                            shadow=[ft.BoxShadow(blur_radius=18, spread_radius=1, color="#B08C6CFF"),
                                    ft.BoxShadow(blur_radius=26, spread_radius=2, color="#7026C6FA")])
            tiles.append(ft.Container(ft.Column([
                ft.Text("?" if hidden else str(n[t]), size=22, weight=ft.FontWeight.BOLD, color=TXT), name],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2),
                border_radius=14, padding=ft.Padding.symmetric(vertical=8, horizontal=2), expand=True, **look))
        prog = milestones.progress(store)
        earned = sum(1 for p_ in prog if p_[4])
        nxt = milestones.next_one(store)
        unlock = [ft.Container(ft.Column([
            ft.Row([ft.Row([ft.Icon(ft.Icons.EMOJI_EVENTS, color="#FFC440", size=18),
                            ft.Text("Milestones", color=TXT, weight=ft.FontWeight.BOLD)], spacing=6, tight=True),
                    ft.Text(f"{earned} of {len(prog)}  ›", color="#FFC440")],
                   alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            *([ft.Text(f"Next: {nxt[0]}, {nxt[1]} of {nxt[2]}", color=SUB, size=12),
               ft.ProgressBar(value=min(1, nxt[1] / nxt[2]), color="#FFC440", bgcolor="#2C2F40")] if nxt else [])]),
            bgcolor=PANEL, border_radius=16, padding=14, on_click=lambda e: milestones_view())]
        def mini_card(c):
            """A small copy of the approved card: square corners, bold silver frame, the card back picked in
            Settings (indigo by default), the tier colour only on the name."""
            t = c["tier"]; col = TIER_COLOR[t]; k = 0.4
            head = strip(ft.Row([tier_name(t, col, 10),
                                 ft.Row([ft.Icon(ft.Icons.STAR, color="white", size=8) for _ in range(rarity.STARS[t])],
                                        spacing=0)], spacing=3, tight=True), alpha="FF",
                         pad=ft.Padding.only(left=4, top=1, bottom=1, right=18))
            from goodeye import guides as gd
            photo = ft.Container(image=ft.DecorationImage(src=preview_of(gd.guided_copy(c["path"], c.get("guides"))),
                                                          fit=ft.BoxFit.CONTAIN),
                                 expand=True)            # the whole photo, never cropped
            face = ft.Container(ft.Column([head, photo,
                                           strip(ft.Text(str(c["score"]), color=TXT, size=14, weight=ft.FontWeight.BOLD),
                                                 pad=ft.Padding.only(left=5, right=16))],
                                          spacing=4), padding=6, expand=True, **card_bg(store.settings.card_back))
            box = silver_frame(face, None, None, edge=4)
            box.expand = True
            box.on_click = lambda e, c=c: open_photo(c["path"], c.get("guides"))
            box.on_long_press = lambda e, c=c: card_menu(c, in_collection=True, after=lambda w: show(collection_view()))
            return box

        grid = ft.GridView(runs_count=3, spacing=8, run_spacing=8, child_aspect_ratio=0.68, expand=True,
                           controls=[mini_card(c) for c in reversed(store.cards)])
        if not store.settings.rarities:
            return ft.Column([ft.Text("My collection", size=24, weight=ft.FontWeight.BOLD, color=TXT),
                              ft.Text("Rarities and collecting are off in Settings.", color=SUB)])
        if not store.cards:                      # nothing saved yet: a fan of card backs waiting to be filled
            def back(angle, dx, op):
                return ft.Container(ft.Image(src="card_back.png", fit=ft.BoxFit.FILL), width=96, height=144,
                                    left=dx, top=10, rotate=ft.Rotate(angle, alignment=ft.Alignment(0, 1)),
                                    opacity=op, border=ft.Border.all(3, "#C8CCD6"),
                                    shadow=[ft.BoxShadow(blur_radius=18, color="#556C5CFF")])
            fan = ft.Container(ft.Stack([back(-0.26, 34, 0.55), back(0.26, 130, 0.55), back(0, 82, 1)],
                                        width=260, height=170), alignment=ft.Alignment(0, 0))
            empty = ft.Container(ft.Column([
                fan,
                ft.Text("Your collection is waiting", size=20, weight=ft.FontWeight.BOLD, color=TXT,
                        text_align=ft.TextAlign.CENTER),
                ft.Text("Save a card from the circle and it lands here, counted by its gem from Quartz to "
                        "Masterpiece.", size=14, color=SUB, text_align=ft.TextAlign.CENTER),
                ft.Container(height=6),
                big_button("Take a look", lambda e: go_tab(0))],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=8),
                padding=ft.Padding.symmetric(horizontal=12, vertical=10))
            return ft.Column([ft.Text("My collection", size=24, weight=ft.FontWeight.BOLD, color=TXT),
                              ft.Row(tiles, spacing=6), *unlock, empty],
                             expand=True, spacing=12, scroll=ft.ScrollMode.AUTO)
        return ft.Column([ft.Text("My collection", size=24, weight=ft.FontWeight.BOLD, color=TXT),
                          ft.Row(tiles, spacing=6), *unlock,
                          ft.Text("Hold a card to save it to your phone or delete it.", color=SUB, size=12),
                          grid], expand=True, spacing=12)

    # ---------- settings ----------
    def settings_view():
        st = store.settings
        def sw(label, attr, sub=None):
            def changed(e):
                setattr(st, attr, e.control.value); collection.save(store)
            col = [ft.Text(label, color=TXT, size=16)]
            if sub:
                col.append(ft.Text(sub, color=SUB, size=12))
            return ft.Row([ft.Column(col, expand=True, spacing=2),
                           ft.Switch(value=getattr(st, attr), active_color=VIOLET, on_change=changed)])
        def back_swatch(name):
            on = cardbacks.pick(st.card_back) == name
            def choose(e, n=name):
                st.card_back = n; collection.save(store); show(settings_view())
            sw_box = ft.Container(width=46, height=62, border=ft.Border.all(3 if on else 1, VIOLET if on else "#4A4E60"),
                                  content=ft.Icon(ft.Icons.CHECK, color="white", size=20) if on else None,
                                  alignment=ft.Alignment(0, 0), on_click=choose, **card_bg(name))
            return ft.Column([sw_box, ft.Text(name, color=TXT if on else SUB, size=11)],
                             horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=4, tight=True)
        backs = ft.Column([ft.Text("Card back", color=TXT, size=16),
                           ft.Text("The color inside your cards. Indigo is the default.", color=SUB, size=12),
                           ft.Row([back_swatch(n) for n in cardbacks.BACKS], wrap=True, spacing=10, run_spacing=10)],
                          spacing=6)
        return ft.Column(scroll=ft.ScrollMode.AUTO, spacing=14, controls=[
            ft.Text("Settings", size=24, weight=ft.FontWeight.BOLD, color=TXT),
            ft.Text("Cards", color=TXT, size=18, weight=ft.FontWeight.W_600),
            backs,
            sw("Card reveal", "card_reveal", "Turn it off for a plain grid of photos."),
            sw("Rarities and collecting", "rarities", "Turn it off to hide tiers and unlocks. Every filter stays available."),
            ft.Text("Photos", color=TXT, size=18, weight=ft.FontWeight.W_600),
            sw("Shooting tips", "shooting_tips", "Ideas to make each photo even better. Turn them off any time."),
            sw("Shutter sound", "shutter_sound", "A click each time the camera takes a photo."),
            sw("Best of a burst", "blink_blur_check", "Marks the best shot when you took several near-same ones."),
            sw("Golden hour check", "golden_hour_check", "Uses the photo's own time and place, worked out on your phone."),
            ft.Text("Saved and shared photos are always plain photos, never cards.", color=SUB, size=12),
            ft.Text("How Good Eye works", color=TXT, size=18, weight=ft.FontWeight.W_600),
            ft.Text("Pick photos or take new ones with the camera at the top. Tap Take a look, and each photo "
                    "is polished and scored out of 100: up to 60 for how well it's taken (sharp focus, exposure, clean "
                    "detail, a level horizon, true color), plus up to 40 bonus points for the good things it finds, like people, scenery or golden hour light. "
                    "The card's BONUS list names every one, like +18 Rule of thirds or +6 Golden hour light, and "
                    "they add up to the bonus. Good Eye never takes points off: a photo without those things "
                    "simply earns fewer.", color=SUB, size=13),
            ft.Text("The score sets the card's gem: Quartz under 60, Sapphire 60, Emerald 70, Ruby 80, "
                    "Diamond 90 and Masterpiece 97 and up. Your originals are never changed.", color=SUB, size=13),
            ft.Text("At the top, the trophy shows your best score and opens that photo, and the card count "
                    "opens your collection.", color=SUB, size=13)])

    # ---------- learn: how good photos are framed ----------
    learn_state = {"key": learn.TOPICS[0]["key"], "guide": True}

    def learn_view():
        """Built once per visit and changed in place, so the row of techniques stays where you scrolled it.
        A swipe sideways anywhere on the page moves to the next or the previous technique."""
        keys = [t["key"] for t in learn.TOPICS]
        chips, words = [], {}

        def topic():
            return learn.TOPICS[keys.index(learn_state["key"])]

        def draw_chips():
            for t, (box, label) in zip(learn.TOPICS, chips):
                on = t["key"] == learn_state["key"]
                box.gradient = GRAD if on else None
                box.border = None if on else ft.Border.all(1.5, "#6E62C8")
                label.color = "white" if on else TXT
                label.weight = ft.FontWeight.BOLD if on else ft.FontWeight.NORMAL

        def draw():
            t = topic()
            pic.src = f"learn/{t['key']}{'-guide' if learn_state['guide'] else ''}.jpg"
            note.value = ("Example picture made by Good Eye. Tap it to " +
                          ("hide the guide." if learn_state["guide"] else "show the guide.") +
                          " Swipe sideways for the next one.")
            title.value, also.value = t["title"], t["also"]
            body_text.controls = [ft.Text(p, size=15, color=TXT) for p in t["text"]]
            points.value = f"Good Eye gives up to +{t['points']} bonus points for it"
            tip.value = "Try it: " + t["tip"]
            draw_chips()

        def go_to(k, scroll=True):
            learn_state.update(key=k, guide=True)
            draw()
            try:
                page.update()
            except Exception:
                pass
            if scroll:                              # bring the chosen technique into view in the row
                try:
                    page.run_task(row.scroll_to, scroll_key=f"learn-{k}", duration=250)
                except Exception:
                    pass

        def step(d):
            i = (keys.index(learn_state["key"]) + d) % len(keys)
            go_to(keys[i])

        def flip(e):
            learn_state["guide"] = not learn_state["guide"]
            draw(); page.update()

        drag = {"dx": 0.0}

        def drag_start(e):
            drag["dx"] = 0.0

        def drag_move(e):
            d = getattr(e, "primary_delta", None)
            if d is None:
                ld = getattr(e, "local_delta", None)
                d = getattr(ld, "x", 0) if ld is not None else 0
            drag["dx"] += d or 0

        def drag_end(e):
            v = getattr(e, "primary_velocity", None) or getattr(e, "velocity_x", None) or 0
            dx = drag["dx"]; drag["dx"] = 0.0
            if abs(v) > 300 or abs(dx) > 60:        # left goes to the next technique, right to the one before
                step(1 if (v or -dx) < 0 else -1)

        for t in learn.TOPICS:
            label = ft.Text(t["tab"], size=14)
            box = ft.Container(label, key=ft.ScrollKey(f"learn-{t['key']}"), border_radius=18,
                               padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                               on_click=lambda e, k=t["key"]: go_to(k, scroll=False))
            chips.append((box, label))
        row = ft.Row([b for b, _ in chips], spacing=8, scroll=ft.ScrollMode.AUTO)
        pic = ft.Image(src="", fit=ft.BoxFit.CONTAIN, gapless_playback=True)
        note = ft.Text("", color=SUB, size=11)
        title = ft.Text("", size=22, weight=ft.FontWeight.BOLD, color=TXT)
        also = ft.Text("", size=13, color="#A0CDFF")
        body_text = ft.Column(spacing=10)
        points = ft.Text("", size=15, weight=ft.FontWeight.BOLD, color="#78E68C")
        tip = ft.Text("", color=TXT, size=14, expand=True)
        draw()
        page_col = ft.Column(scroll=ft.ScrollMode.AUTO, spacing=10, expand=True, controls=[
            ft.Text("Learn", size=26, weight=ft.FontWeight.BOLD, color=TXT),
            ft.Text("How great photos are framed", color=SUB, size=14),
            row,
            ft.Container(pic, on_click=flip, border=ft.Border.all(2, "#C8C8D7")),
            note, title, also, body_text, points,
            ft.Container(ft.Row([ft.Icon(ft.Icons.LIGHTBULB, color="#FFCD46", size=26), tip],
                                spacing=10, vertical_alignment=ft.CrossAxisAlignment.START),
                         bgcolor="#1C183C", border=ft.Border.all(1.5, "#8C6EFF"), border_radius=14, padding=14),
            ft.Container(height=8)])
        page_col.go_to = go_to; page_col.step = step     # for the tests
        return ft.GestureDetector(content=page_col, on_horizontal_drag_start=drag_start,
                                  on_horizontal_drag_update=drag_move, on_horizontal_drag_end=drag_end)

    TABS = [lambda: home_screen(), lambda: collection_view(), lambda: learn_view(), lambda: settings_view()]

    def nav_change(e):
        i = e.control.selected_index
        leave_then(lambda: show(TABS[i](), ring=i == 2))   # Learn sits on the circle's deep indigo

    def home_screen():
        if not getattr(home, "_has_button", False):
            home.controls.append(big_button("Take a look", start, "Your originals stay untouched"))
            home.controls.append(ft.Container(height=4))
            home._has_button = True
        home.expand = True
        return home

    # ---------- app bar: emblem and name, best score, card count, camera ----------
    best_text = ft.Text("", color="#FFC440", weight=ft.FontWeight.BOLD, size=14)
    count_text = ft.Text("0", color=TXT, weight=ft.FontWeight.W_600, size=14)
    best_pill = ft.Container(ft.Row([ft.Icon(ft.Icons.EMOJI_EVENTS, color="#FFC440", size=18), best_text], spacing=4,
                                    tight=True),
                             bgcolor=PANEL, border=ft.Border.all(1, "#34384A"), border_radius=18,
                             padding=ft.Padding.symmetric(horizontal=10, vertical=6), tooltip="Your best score",
                             on_click=lambda e: open_best())
    cards_pill = ft.Container(ft.Row([ft.Icon(ft.Icons.FILTER_NONE, color=TXT, size=16), count_text], spacing=6,
                                     tight=True),
                              bgcolor=PANEL, border=ft.Border.all(1, "#34384A"), border_radius=18,
                              padding=ft.Padding.symmetric(horizontal=10, vertical=6), tooltip="Your cards",
                              on_click=lambda e: go_tab(1))
    camera_btn = ft.Container(ft.Icon(ft.Icons.PHOTO_CAMERA, color="white", size=22), width=44, height=44,
                              border_radius=22, gradient=GRAD, alignment=ft.Alignment(0, 0), tooltip="Take a photo",
                              visible=is_phone or bool(os.environ.get("GOODEYE_QA_CAMERA")),   # the check opens it too
                              on_click=lambda e: page.run_task(open_camera))
    wordmark = ft.Text("GOOD EYE", size=20, weight=ft.FontWeight.W_800, style=ft.TextStyle(
        letter_spacing=1, foreground=ft.Paint(gradient=ft.PaintLinearGradient((0, 0), (110, 0), ["#C8BEFF", CYAN]))))

    def refresh_bar():
        best = max((c for c in store.cards), key=lambda c: c.get("score", 0), default=None)
        best_pill.visible = best is not None
        best_text.value = str(best["score"]) if best else ""
        count_text.value = str(len(store.cards))

    def open_best():
        best = max(store.cards, key=lambda c: c.get("score", 0), default=None)
        if best:
            open_photo(best["path"], best.get("guides"))

    def go_tab(i):
        def go():
            nav_bar.selected_index = i
            show(TABS[i](), ring=i == 2)
        leave_then(go)

    def go_home():
        """The Good Eye emblem and name: back to the first screen, where you pick photos."""
        while len(page.views) > 1:
            page.views.pop()
        go_tab(0)

    app_bar = ft.AppBar(
        automatically_imply_leading=False, bgcolor=BG, elevation=0, toolbar_height=84, title_spacing=16,
        title=ft.Column([
            ft.Row([ft.Container(ft.Row([ft.Image(src="icon.png", width=40, height=40),
                                         ft.Column([wordmark, ft.Text("photo grader", size=11, color=SUB)],
                                                   spacing=0, tight=True)], spacing=8, tight=True),
                                 on_click=lambda e: go_home(), tooltip="Back to the first screen"),
                    ft.Container(expand=True), best_pill, cards_pill, camera_btn], spacing=8,
                   vertical_alignment=ft.CrossAxisAlignment.CENTER),
            ft.Container(height=2, gradient=GRAD)], spacing=10, tight=True))
    refresh_bar()

    camera_done = {}

    async def open_camera(e=None):
        """The phone camera inside Good Eye. Every photo you take goes into your sights."""
        import flet_camera as fc
        import time
        shots = []
        taken = ft.Text("0 taken", color="white", size=13)
        cam = fc.Camera(expand=True, preview_enabled=True)
        note = ft.Text("", color="#FFC440", visible=False, text_align=ft.TextAlign.CENTER)
        flash = ft.Container(bgcolor="white", opacity=0, left=0, right=0, top=0, bottom=0, ignore_interactions=True,
                             animate_opacity=ft.Animation(260, ft.AnimationCurve.EASE_OUT))

        async def blink():
            """A quick white flash so you can see the photo was taken."""
            flash.opacity = 0.95; page.update()
            await asyncio.sleep(0.07)
            flash.opacity = 0; page.update()

        click = None

        def load_click():
            """The shutter sound (assets/shutter.wav, made for Good Eye), loaded once when it's on."""
            nonlocal click
            if click is None:
                try:
                    import flet_audio as fa
                    click = fa.Audio(src="shutter.wav", volume=0.8)
                    page.services.append(click)
                except Exception:
                    click = None
        if store.settings.shutter_sound:
            load_click()

        def sound_tap(e):
            """Turns the shutter sound on or off; Good Eye remembers it for the next time the camera opens."""
            store.settings.shutter_sound = not store.settings.shutter_sound
            collection.save(store)
            if store.settings.shutter_sound:
                load_click()
            sound_btn.icon = ft.Icons.VOLUME_UP if store.settings.shutter_sound else ft.Icons.VOLUME_OFF
            sound_btn.tooltip = "Shutter sound on" if store.settings.shutter_sound else "Shutter sound off"
            page.update()

        async def snap_sound():
            try:
                await click.play()
            except Exception:
                pass

        # One photo at a time, with no backlog: a tap while a photo is still being taken is ignored (the shutter
        # dims while it's busy), so the camera never goes on taking photos after you stop tapping (FJ, Dec 26).
        # Each photo is saved in the background, so the shutter is ready again as soon as the camera is; every
        # photo gets its own file name, and Done waits for the last one to be saved.
        busy = {"shot": False, "sport": False, "stop": False}
        saving = []

        def save_shot(data):
            """Saves one photo. A photo that came out all black (the camera gave an empty picture) isn't kept."""
            try:
                import io
                from PIL import Image as _I
                im = _I.open(io.BytesIO(data)); im.draft("L", (160, 160)); im = im.convert("L"); im.thumbnail((160, 160))
                if max(im.getextrema()) < 12:
                    return None
            except Exception:
                pass
            folder = collection.data_dir() / "camera"
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / f"goodeye_{time.strftime('%Y%m%d_%H%M%S')}_{time.time_ns() % 10**9}_{len(shots)}.jpg"
            path.write_bytes(data)
            return str(path)

        async def keep(data):
            try:
                path = await asyncio.to_thread(save_shot, data)
            except Exception:
                return
            if path is None:
                note.value = "That photo came out black, so it wasn't kept. Try again with more light or the flash."
                note.visible = True; page.update()
                return
            shots.append(path)
            taken.value = f"{len(shots)} taken"
            page.update()

        async def take_one(feedback=True, screen_flash=True):
            """Takes one photo now. Returns True when the camera gave a photo."""
            lit = screen_flash and flash_state["i"] and front_lens()
            if lit:                                      # front camera in the dark: the screen turns bright white
                flash.animate_opacity = None; flash.opacity = 1; page.update()
                await asyncio.sleep(0.35)                # long enough for the camera to see the light
            elif feedback:
                page.run_task(blink)
            if feedback and click and store.settings.shutter_sound:
                page.run_task(snap_sound)
            data = None
            for attempt in range(2):
                try:                                      # a camera that never answers can't hold the app up
                    data = await asyncio.wait_for(cam.take_picture(), timeout=6)
                    break
                except Exception:
                    if not cam_ok["on"]:
                        break
                    await asyncio.sleep(0.15)
            if lit:
                flash.animate_opacity = ft.Animation(260, ft.AnimationCurve.EASE_OUT); flash.opacity = 0
                page.update()
            if not data:
                return False
            t = asyncio.ensure_future(keep(data)); saving.append(t)
            return True

        def ready(on):
            shutter.opacity = 1 if on else 0.55
            page.update()

        count_down = ft.Text("", size=96, weight=ft.FontWeight.BOLD, color="white", visible=False,
                             style=ft.TextStyle(shadow=[ft.BoxShadow(blur_radius=18, color="#B0000000")]))
        timer_run = {"on": False}

        cam_ok = {"on": False}                           # set once the camera has opened

        async def shoot(e):
            if not cam_ok["on"]:
                return
            if timer_run["on"]:                          # a tap during the countdown stops it
                timer_run["on"] = False
                return
            if busy["shot"] or busy["sport"]:
                return                                   # still taking the last photo: this tap doesn't queue up
            secs = store.settings.camera_timer
            if secs:
                timer_run["on"] = True
                for n in range(secs, 0, -1):
                    count_down.value = str(n); count_down.visible = True; page.update()
                    await asyncio.sleep(1)
                    if not timer_run["on"]:
                        break
                count_down.visible = False; page.update()
                if not timer_run["on"]:
                    return
                timer_run["on"] = False
            busy["shot"] = True; ready(False)
            try:
                ok = await take_one()
            finally:
                busy["shot"] = False; ready(True)
            note.visible = not ok
            if not ok:
                note.value = "That photo didn't save. Try again."
            page.update()

        async def sport(e):
            """Sport mode: 10 photos in a fast burst. The flash is off for them, since it can't keep up."""
            if busy["shot"] or busy["sport"] or not cam_ok["on"]:
                return
            busy["sport"] = True; ready(False)
            was = flash_state["i"]
            if was:
                try:
                    await cam.set_flash_mode(fc.FlashMode.OFF)
                except Exception:
                    pass
                note.value = "Sport mode takes 10 in a row. The flash is off for these, since it can't keep up."
            else:
                note.value = "Sport mode: 10 in a row."
            note.visible = True
            got = 0
            try:
                busy["stop"] = False
                for k in range(10):
                    if busy["stop"]:
                        break
                    sport_btn.content.controls[1].value = f"{k + 1} of 10"; page.update()
                    if await take_one(screen_flash=False):      # the shutter sound for every one of the 10
                        got += 1
                    else:
                        break                             # the camera stopped answering: end the burst
            finally:
                if was:
                    try:
                        await cam.set_flash_mode(flash_modes[was][0])
                    except Exception:
                        pass
                sport_btn.content.controls[1].value = "Sport"
                busy["sport"] = False; ready(True)
            if got:
                store.sport_bursts += 1; collection.save(store)
            note.value = f"Sport mode took {got} photos." if got == 10 else f"Sport mode took {got} of 10 photos."
            page.update()
            await asyncio.sleep(2.5)
            note.visible = False
            page.update()

        closing = {"on": False}

        async def done(e):
            if closing["on"]:                          # a second tap on Done while the first is finishing
                return
            closing["on"] = True
            timer_run["on"] = False; busy["stop"] = True   # stop a countdown or a Sport burst
            for _ in range(30):                        # let photos still being taken or saved finish first (3 s at most)
                if not busy["shot"] and not busy["sport"] and all(t.done() for t in saving):
                    break
                await asyncio.sleep(0.1)
            if page.views and page.views[-1].route == "/camera":
                page.views.pop()
            page.on_keyboard_event = before_keys
            if click in page.services:
                page.services.remove(click)
            if shots:
                await add_paths(state["paths"] + shots)
            go_tab(0)
            if store.settings.rarities:
                celebrate(milestones.check(store))     # a first Sport mode burst
            page.update()

        lenses = {"all": [], "now": None}

        async def flip(e):
            """Switches between the back camera and the front (selfie) camera."""
            cams = lenses["all"]
            if len(cams) < 2:
                return
            now = lenses["now"]
            other = [c for c in cams if c.lens_direction != getattr(now, "lens_direction", None)] or \
                    [c for c in cams if c is not now]
            try:
                await cam.initialize(other[0], fc.ResolutionPreset.VERY_HIGH, enable_audio=False)
                lenses["now"] = other[0]
                flash_state["i"] = 0; flash_btn.icon = ft.Icons.FLASH_OFF; flash_btn.icon_color = "white"
            except Exception:
                pass
            page.update()

        shutter = ft.Container(width=76, height=76, border_radius=38, bgcolor="white",
                               border=ft.Border.all(5, "#7C5CFF"), on_click=shoot)
        flip_btn = ft.IconButton(ft.Icons.CAMERASWITCH_OUTLINED, icon_color="white", icon_size=26,
                                 tooltip="Switch camera", on_click=flip, visible=False)
        sound_btn = ft.IconButton(ft.Icons.VOLUME_UP if store.settings.shutter_sound else ft.Icons.VOLUME_OFF,
                                  icon_color="white", icon_size=24, on_click=sound_tap,
                                  tooltip="Shutter sound on" if store.settings.shutter_sound else "Shutter sound off")
        # the flash: off, on for each photo, or left on as a light; a tap moves to the next
        flash_modes = [(fc.FlashMode.OFF, ft.Icons.FLASH_OFF, "Flash off"),
                       (fc.FlashMode.ALWAYS, ft.Icons.FLASH_ON, "Flash on"),
                       (fc.FlashMode.TORCH, ft.Icons.FLASHLIGHT_ON, "Light on")]
        flash_state = {"i": 0}

        def front_lens():
            return getattr(lenses["now"], "lens_direction", None) == fc.CameraLensDirection.FRONT

        async def flash_tap(e):
            if front_lens():                             # the selfie camera: the screen itself is the flash
                i = 0 if flash_state["i"] else 1
                flash_state["i"] = i
                flash_btn.icon = ft.Icons.FLASH_ON if i else ft.Icons.FLASH_OFF
                flash_btn.tooltip = "Screen flash on" if i else "Flash off"
                flash_btn.icon_color = "#FFC440" if i else "white"
                page.update()
                return
            i = (flash_state["i"] + 1) % len(flash_modes)
            mode, icon, tip = flash_modes[i]
            try:
                await cam.set_flash_mode(mode)
            except Exception:
                return                                   # this camera has no flash
            flash_state["i"] = i
            flash_btn.icon, flash_btn.tooltip = icon, tip
            flash_btn.icon_color = "#FFC440" if i else "white"
            page.update()

        flash_btn = ft.IconButton(ft.Icons.FLASH_OFF, icon_color="white", icon_size=28, tooltip="Flash off",
                                  on_click=flash_tap)
        timer_icons = {0: ft.Icons.TIMER_OFF, 3: ft.Icons.TIMER_3, 10: ft.Icons.TIMER_10}

        def timer_tap(e):
            """Self-timer: off, 3 seconds or 10 seconds; Good Eye remembers it."""
            order = [0, 3, 10]
            st_ = store.settings
            st_.camera_timer = order[(order.index(st_.camera_timer if st_.camera_timer in order else 0) + 1) % 3]
            collection.save(store)
            timer_btn.icon = timer_icons[st_.camera_timer]
            timer_btn.icon_color = "#FFC440" if st_.camera_timer else "white"
            timer_btn.tooltip = f"Timer {st_.camera_timer} seconds" if st_.camera_timer else "Timer off"
            page.update()

        timer_btn = ft.IconButton(timer_icons.get(store.settings.camera_timer, ft.Icons.TIMER_OFF),
                                  icon_color="#FFC440" if store.settings.camera_timer else "white", icon_size=26,
                                  tooltip="Timer off", on_click=timer_tap)

        # the thirds grid: one see-through picture with the lines on it, stretched over the live picture
        grid = ft.Container(ft.Image(src="camera_grid.png", fit=ft.BoxFit.FILL), left=0, right=0, top=0, bottom=0,
                            ignore_interactions=True, visible=store.settings.camera_grid)

        def grid_tap(e):
            """The thirds grid over the picture, which lines up with Good Eye's rule of thirds; remembered."""
            store.settings.camera_grid = not store.settings.camera_grid
            collection.save(store)
            grid.visible = store.settings.camera_grid
            grid_btn.icon = ft.Icons.GRID_ON if grid.visible else ft.Icons.GRID_OFF
            grid_btn.icon_color = "#FFC440" if grid.visible else "white"
            page.update()

        grid_btn = ft.IconButton(ft.Icons.GRID_ON if store.settings.camera_grid else ft.Icons.GRID_OFF,
                                 icon_color="#FFC440" if store.settings.camera_grid else "white", icon_size=26,
                                 tooltip="Grid lines", on_click=grid_tap)

        sport_btn = ft.Container(ft.Row([ft.Icon(ft.Icons.DIRECTIONS_RUN, color="white", size=20),
                                         ft.Text("Sport", color="white", size=13, weight=ft.FontWeight.W_600)],
                                        spacing=4, tight=True),
                                 bgcolor="#66000000", border=ft.Border.all(1.5, "#7C5CFF"), border_radius=18,
                                 padding=ft.Padding.symmetric(horizontal=12, vertical=7), tooltip="Sport mode: 10 photos in a row",
                                 on_click=sport)
        # either volume button takes a photo while the camera is open
        before_keys = getattr(page, "on_keyboard_event", None)

        async def keys(e):
            k = str(getattr(e, "key", "") or "")
            if "Volume" in k and page.views and page.views[-1].route == "/camera":
                await shoot(None)
            elif before_keys and not (page.views and page.views[-1].route == "/camera"):
                r = before_keys(e)
                if asyncio.iscoroutine(r):
                    await r
        page.on_keyboard_event = keys

        camera_done["fn"] = done
        # The camera's live picture sits in the stack exactly as in the build where it worked (Dec 25). The layer
        # for tap to focus and pinch to zoom stopped the live picture on a phone, so it's left out for now.
        page.views.append(ft.View(route="/camera", bgcolor="black", padding=0, controls=[
            ft.Stack([cam, grid,
                      ft.Container(ft.Column([count_down, note], tight=True,
                                             horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                                   alignment=ft.Alignment(0, 0), padding=30),
                      flash,
                      # the flash, the timer and the grid on the top left, over the picture
                      ft.Container(ft.Row([flash_btn, timer_btn, grid_btn], spacing=0), left=8, top=36),
                      ft.Container(sport_btn, right=12, top=42)],          # Sport mode on the top right
                     expand=True),
            # the count on the left, the shutter in the middle; the sound, the camera switch and Done on the
            # right. Each side is the same width, so the shutter stays centred
            ft.Container(ft.Row([ft.Container(taken, width=140, alignment=ft.Alignment(-1, 0)), shutter,
                                 ft.Container(ft.Row([sound_btn, flip_btn, ft.TextButton("Done", on_click=done)],
                                                     spacing=0, tight=True, alignment=ft.MainAxisAlignment.END),
                                              width=140, alignment=ft.Alignment(1, 0))],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER),
                         padding=ft.Padding.symmetric(vertical=16, horizontal=12), bgcolor="black")]))
        page.update()
        try:
            cams = await cam.get_available_cameras()
            back = [c for c in cams if c.lens_direction == fc.CameraLensDirection.BACK] or cams
            if not back:
                raise RuntimeError("no camera")
            # the phone asks once for camera access the first time this runs
            await cam.initialize(back[0], fc.ResolutionPreset.VERY_HIGH, enable_audio=False)
            lenses["all"], lenses["now"] = cams, back[0]
            await asyncio.sleep(0.6)                         # let the camera settle its focus and light first
            cam_ok["on"] = True
            flip_btn.visible = len(cams) > 1                 # only shown when the phone has a second camera
            page.update()
        except Exception as err:
            denied = any(w in str(err).lower() for w in ("denied", "permission", "access"))
            note.value = ("Camera access is off for Good Eye. You can turn it on in your phone's Settings, under "
                          "Apps, Good Eye, Permissions." if denied else
                          "Good Eye couldn't open the camera just now. Tap Done and open it again.")
            note.visible = True
            page.update()

    nav_bar = ft.NavigationBar(bgcolor=PANEL, on_change=nav_change, destinations=[
        ft.NavigationBarDestination(icon=ft.Icons.REMOVE_RED_EYE, label="Take a look"),
        ft.NavigationBarDestination(icon=ft.Icons.STYLE, label="Collection"),
        ft.NavigationBarDestination(icon=ft.Icons.MENU_BOOK, label="Learn"),
        ft.NavigationBarDestination(icon=ft.Icons.SETTINGS, label="Settings")])
    page.add(ft.SafeArea(body, expand=True))
    splash_secs = float(os.environ.get("GOODEYE_SPLASH_SECONDS", "4.1"))   # whole intro, incl. 1 s on the logo
    if splash_secs > 0:
        page.padding = 0
        show(ft.Container(ft.Image(src="splash.webp", fit=ft.BoxFit.COVER, gapless_playback=True),
                          expand=True, bgcolor="#08090E", alignment=ft.Alignment(0, 0)))
        await asyncio.sleep(splash_secs)
        page.padding = 16
    def view_pop(e):
        if len(page.views) > 1:
            if page.views[-1].route == "/camera":       # the back gesture on the camera does what Done does
                done_btn = camera_done.get("fn")
                if callable(done_btn):
                    page.run_task(done_btn, None); return
            page.views.pop(); page.update()
    page.on_view_pop = view_pop                     # the phone's back gesture closes an open card or photo
    page.navigation_bar = nav_bar
    page.appbar = app_bar
    show(home_screen())
    demo = os.environ.get("GOODEYE_DEMO_DIR")     # only for the automatic screen check; never set in the apps
    if demo:
        from pathlib import Path as _P
        if os.environ.get("GOODEYE_DEMO_MASTER"):  # the check also shows the first-Masterpiece screen
            store.photos_seen = 0
        await add_paths(sorted(str(p) for p in _P(demo).glob("*.jpg")))
        if not os.environ.get("GOODEYE_DEMO_HOLD"):
            await start(None)


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")
