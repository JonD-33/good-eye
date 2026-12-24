"""Good Eye app screens (Flet). Android first: everything fits a narrow phone."""
from __future__ import annotations
import asyncio
import os
import flet as ft
from goodeye import session, filters, rarity, polish, collection

BG = "#0B0C11"; PANEL = "#151720"; TXT = "#ECEEF5"; SUB = "#969CB2"
VIOLET = "#7C5CFF"; CYAN = "#26C6FA"
TIER_COLOR = {"Quartz": "#F5F5FA", "Sapphire": "#5055EB", "Emerald": "#19AF5F",
              "Ruby": "#F03250", "Diamond": "#FFFFFF", "Masterpiece": "#FFFFFF"}
GRAD = ft.LinearGradient(begin=ft.Alignment(-1, 0), end=ft.Alignment(1, 0), colors=[VIOLET, CYAN])


def big_button(text, on_click, sub=None):
    body = [ft.Text(text, size=20, weight=ft.FontWeight.BOLD, color="white")]
    if sub:
        body.append(ft.Text(sub, size=12, color="white"))
    return ft.Container(ft.Column(body, spacing=2, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        gradient=GRAD, border_radius=40, padding=16, on_click=on_click,
                        alignment=ft.Alignment(0, 0))


def stars(n):
    return ft.Row([ft.Icon(ft.Icons.STAR, color="white", size=16) for _ in range(n)], spacing=2)


async def main(page: ft.Page):
    page.title = "Good Eye"
    page.bgcolor = BG
    page.padding = 16
    page.theme_mode = ft.ThemeMode.DARK
    store = collection.load()
    state = {"paths": [], "opts": session.Options(), "cards": [], "i": 0, "news": {}}
    picker = ft.FilePicker()
    page.services.append(picker)

    # ---------- home ----------
    count = ft.Text("Pick photos to polish", size=22, weight=ft.FontWeight.BOLD, color=TXT)
    bank = ft.GridView(runs_count=4, spacing=6, run_spacing=6, height=190)
    auto_sw = ft.Switch(value=True, active_color=VIOLET)
    strength = ft.SegmentedButton(selected=["Natural"], segments=[
        ft.Segment(value=v, label=ft.Text(v)) for v in ("Subtle", "Natural", "Bold")])
    filter_row = ft.Row(scroll=ft.ScrollMode.AUTO, spacing=10)
    filter_strength = ft.Slider(min=0, max=100, value=70, visible=False, active_color=CYAN)

    def choose_filter(name):
        state["opts"].filter_name = name
        filter_strength.visible = name != filters.DEFAULT
        for c in filter_row.controls:
            c.border = ft.Border.all(3, CYAN) if c.data == name else None
        page.update()

    for name in filters.LOOKS:
        filter_row.controls.append(ft.Container(
            ft.Text(name, color=TXT, size=13), data=name, width=78, height=78, bgcolor=PANEL,
            border_radius=14, alignment=ft.Alignment(0, 0),
            border=ft.Border.all(3, CYAN) if name == filters.DEFAULT else None,
            on_click=lambda e, n=name: choose_filter(n)))

    async def pick(e):
        files = await picker.pick_files(allow_multiple=True, file_type=ft.FilePickerFileType.IMAGE)
        if not files:
            return
        state["paths"] = [f.path for f in files if f.path]
        n = len(state["paths"])
        count.value = f"{n} photo{'s' if n != 1 else ''} to polish"
        bank.controls = [ft.Image(src=p, fit=ft.BoxFit.COVER, border_radius=10) for p in state["paths"][:12]]
        page.update()

    home = ft.Column(scroll=ft.ScrollMode.AUTO, spacing=14, controls=[
        ft.Row([ft.Image(src="icon.png", width=40, height=40), ft.Text("Good Eye", size=24, weight=ft.FontWeight.BOLD, color=TXT)]),
        count,
        ft.OutlinedButton("Choose photos", icon=ft.Icons.PHOTO_LIBRARY, on_click=pick),
        bank,
        ft.Container(ft.Row([ft.Column([ft.Text("Good Eye Auto", size=18, weight=ft.FontWeight.BOLD, color=TXT),
                                        ft.Text("Picks the best settings for each photo", color=SUB, size=13)], expand=True),
                             auto_sw]), bgcolor=PANEL, border_radius=20, padding=16,
                     border=ft.Border.all(2, VIOLET)),
        ft.Text("Filter look (optional)", size=17, weight=ft.FontWeight.W_600, color=TXT),
        ft.Text("Goes on top after the polish. Pick None to skip it.", color=SUB, size=13),
        filter_row, filter_strength,
        ft.Row([ft.Text("Strength", color=TXT), strength], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
    ])

    # ---------- working ----------
    ring = ft.ProgressRing(width=140, height=140, stroke_width=10, value=0, color=CYAN)
    working_text = ft.Text("", color=SUB)
    working = ft.Column([ft.Container(height=120), ring, ft.Text("Polishing", size=22, color=TXT), working_text],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=20)

    # ---------- reveal ----------
    card_box = ft.Container()

    def open_photo(path):
        page.views.append(ft.View(route="/photo", bgcolor="black", controls=[
            ft.Row([ft.TextButton("‹ Back to card", on_click=lambda e: close_photo())]),
            ft.InteractiveViewer(ft.Image(src=str(path), fit=ft.BoxFit.CONTAIN), expand=True, max_scale=6)]))
        page.update()

    def close_photo():
        if len(page.views) > 1:
            page.views.pop(); page.update()

    def show_card():
        cards = [c for c in state["cards"] if c.skipped is None]
        if not cards:
            show(summary_view()); return
        c = cards[state["i"]]
        st = store.settings
        color = TIER_COLOR[c.tier] if st.rarities else SUB
        head = (ft.Row([ft.Text(c.tier.upper(), color=color, size=22, weight=ft.FontWeight.BOLD), stars(c.stars)],
                       alignment=ft.MainAxisAlignment.SPACE_BETWEEN) if st.rarities else ft.Text(c.source.name, color=SUB))
        extra = []
        if c.golden_hour:
            extra.append(ft.Container(ft.Text("Golden hour", color="#FFC440", size=13, weight=ft.FontWeight.W_600),
                                      bgcolor="#14100A", border_radius=14, padding=ft.Padding.symmetric(vertical=4, horizontal=10)))
        if st.shooting_tips and c.tip:
            extra.append(ft.Container(ft.Column([ft.Text("Idea for next time, if you like", color=TXT, size=13,
                                                         weight=ft.FontWeight.W_600),
                                                 ft.Text(c.tip, color=SUB, size=13)], spacing=2),
                                      bgcolor="#222434", border_radius=14, padding=10))
        card_box.content = ft.Container(
            ft.Column([
                head,
                ft.Container(image=ft.DecorationImage(src=str(c.output), fit=ft.BoxFit.COVER),
                             border_radius=16, height=420, on_click=lambda e, p=c.output: open_photo(p),
                             alignment=ft.Alignment(1, 1), padding=10,
                             content=ft.Container(ft.Text("Tap photo to open", color="white", size=12),
                                                  bgcolor="#B30A0C14", border_radius=12,
                                                  padding=ft.Padding.symmetric(vertical=4, horizontal=10))),
                ft.Row([ft.Text(str(c.after), size=48, weight=ft.FontWeight.BOLD, color=TXT),
                        ft.Column([ft.Text("score", color=SUB, size=14),
                                   ft.Container(ft.Text(f"+{c.after - c.before} from {c.before}", color="#5ADC8C", size=13),
                                                bgcolor="#16462E", border_radius=12, padding=ft.Padding.symmetric(vertical=3, horizontal=10))],
                                  spacing=4)],
                       alignment=ft.MainAxisAlignment.CENTER, spacing=14),
                ft.Column([ft.Text(f"• {what}: {why}", color=TXT, size=13) for what, why in c.changes[:4]]),
                *extra,
            ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            bgcolor=PANEL, border_radius=26, padding=18, border=ft.Border.all(4, color))
        nav.controls[1].value = f"{state['i'] + 1} of {len(cards)}"
        page.update()

    def step(d):
        n = len([c for c in state["cards"] if c.skipped is None])
        state["i"] += d
        if state["i"] >= n:
            show(summary_view()); return
        state["i"] = max(0, state["i"]); show_card()

    nav = ft.Row([ft.TextButton("Back", on_click=lambda e: step(-1)), ft.Text("", color=SUB),
                  ft.TextButton("Next", on_click=lambda e: step(1))], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
    reveal = ft.Column([nav, ft.GestureDetector(content=card_box,
                        on_horizontal_drag_end=lambda e: step(1 if (e.primary_velocity or 0) < 0 else -1))],
                       scroll=ft.ScrollMode.AUTO)

    # ---------- summary ----------
    def summary_view():
        s = session.summary(state["cards"])
        rows = [ft.Row([ft.Text(t, color=TIER_COLOR[t], weight=ft.FontWeight.BOLD), ft.Text(str(n), color=TXT)],
                       alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                for t, n in s["tiers"].items() if n or t != rarity.SECRET]
        return ft.Column([ft.Text("Summary", size=24, weight=ft.FontWeight.BOLD, color=TXT),
                          ft.Text(f"{s['polished']} polished, {s['skipped']} near-same shots left as they were", color=SUB),
                          ft.Text(f"Average score change: +{s['average_gain']}", color=TXT),
                          *[ft.Text(f"Unlocked: {u}", color="#FFC440", weight=ft.FontWeight.BOLD)
                            for u in state["news"].get("unlocked", []) if store.settings.rarities],
                          ft.Container(ft.Column(rows), bgcolor=PANEL, border_radius=18, padding=16),
                          ft.Text("Polished copies are in a new \"Polished\" folder. Originals are untouched.", color=SUB, size=12),
                          big_button("Polish more photos", lambda e: show(home_screen()))], spacing=14)

    # ---------- flow ----------
    body = ft.Container(expand=True)

    def show(ctrl):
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
        o.settings = polish.Settings(strength=list(strength.selected)[0])
        o.filter_strength = filter_strength.value / 100
        show(working)
        loop = asyncio.get_running_loop()

        def prog(i, n, card):
            ring.value = i / n; working_text.value = f"{i} of {n}"
            loop.call_soon_threadsafe(page.update)
        state["cards"] = await asyncio.to_thread(session.run, state["paths"], o, prog)
        state["i"] = 0
        state["news"] = collection.add_cards(store, state["cards"]); collection.save(store)
        if not store.settings.card_reveal:
            show(plain_view()); return
        if state["news"].get("first_masterpiece") and store.settings.rarities:
            show(masterpiece_view()); return
        show(reveal); show_card()

    def plain_view():
        done = [c for c in state["cards"] if c.skipped is None]
        grid = ft.GridView(runs_count=3, spacing=6, run_spacing=6, expand=True, controls=[
            ft.Container(ft.Image(src=str(c.output), fit=ft.BoxFit.COVER, border_radius=8),
                         on_click=lambda e, p=c.output: open_photo(p)) for c in done])
        return ft.Column([ft.Text(f"{len(done)} photos polished", size=22, weight=ft.FontWeight.BOLD, color=TXT),
                          grid, big_button("See the summary", lambda e: show(summary_view()))], expand=True)

    def masterpiece_view():
        return ft.Column([ft.Container(height=60),
                          ft.Text("Secret rating found", color="#E1D7FF", size=18),
                          ft.Text("Masterpiece", size=44, weight=ft.FontWeight.BOLD, color="white"),
                          stars(6),
                          ft.Text("The top rating in Good Eye: 6 stars.", color=TXT),
                          big_button("See your cards", lambda e: (show(reveal), show_card()))],
                         horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=16)

    # ---------- collection ----------
    def collection_view():
        n = collection.counts(store)
        tiles = []
        for t in reversed(rarity.TIERS):
            hidden = t == rarity.SECRET and n[t] == 0
            tiles.append(ft.Container(ft.Column([
                ft.Text("?" if hidden else str(n[t]), size=22, weight=ft.FontWeight.BOLD, color=TXT),
                ft.Text("???" if hidden else t, size=11, color=SUB if hidden else TIER_COLOR[t])],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2),
                bgcolor=PANEL, border_radius=14, padding=8, expand=True))
        nxt = collection.next_unlock(store)
        unlock = ([ft.Container(ft.Column([
            ft.Text("Next unlock", color=SUB, size=12),
            ft.Row([ft.Text(nxt[0], color=TXT, weight=ft.FontWeight.BOLD), ft.Text(f"{nxt[3]} of {nxt[2]} {nxt[1]}", color="#FFC440")],
                   alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.ProgressBar(value=min(1, nxt[3] / nxt[2]), color=TIER_COLOR[nxt[1]], bgcolor="#2C2F40")]),
            bgcolor=PANEL, border_radius=16, padding=14)] if nxt else [])
        grid = ft.GridView(runs_count=3, spacing=8, run_spacing=8, child_aspect_ratio=0.72, expand=True, controls=[
            ft.Container(ft.Column([ft.Text(c["tier"].upper(), size=10, color=TIER_COLOR[c["tier"]], weight=ft.FontWeight.BOLD),
                                    ft.Image(src=c["path"], fit=ft.BoxFit.COVER, border_radius=8, height=90),
                                    ft.Text(str(c["score"]), color=TXT, weight=ft.FontWeight.BOLD)], spacing=4),
                         border=ft.Border.all(3, TIER_COLOR[c["tier"]]), border_radius=12, padding=6, bgcolor=PANEL,
                         on_click=lambda e, p=c["path"]: open_photo(p))
            for c in reversed(store.cards)])
        if not store.settings.rarities:
            return ft.Column([ft.Text("My collection", size=24, weight=ft.FontWeight.BOLD, color=TXT),
                              ft.Text("Rarities and collecting are off in Settings.", color=SUB)])
        return ft.Column([ft.Text("My collection", size=24, weight=ft.FontWeight.BOLD, color=TXT),
                          ft.Row(tiles, spacing=6), *unlock, grid], expand=True, spacing=12)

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
        return ft.Column(scroll=ft.ScrollMode.AUTO, spacing=14, controls=[
            ft.Text("Settings", size=24, weight=ft.FontWeight.BOLD, color=TXT),
            ft.Text("Cards", color=TXT, size=18, weight=ft.FontWeight.W_600),
            sw("Card reveal", "card_reveal", "Turn it off for a plain grid of photos."),
            sw("Rarities and collecting", "rarities", "Turn it off to hide tiers and unlocks. Every filter stays available."),
            ft.Text("Photos", color=TXT, size=18, weight=ft.FontWeight.W_600),
            sw("Shooting tips", "shooting_tips", "Off unless you turn it on. Only a tip, nothing to keep up with."),
            sw("Blink and blur check", "blink_blur_check", "Keeps the sharpest of near-same shots."),
            sw("Golden hour check", "golden_hour_check", "Uses the photo's own time and place, worked out on your phone."),
            ft.Text("Saved and shared photos are always plain photos, never cards.", color=SUB, size=12)])

    def nav_change(e):
        i = e.control.selected_index
        show([home_screen, collection_view, settings_view][i]())

    def home_screen():
        if not getattr(home, "_has_button", False):
            home.controls.append(big_button("Polish photos", start, "Your originals stay untouched"))
            home.controls.append(ft.Container(height=24))
            home._has_button = True
        home.expand = True
        return home

    nav_bar = ft.NavigationBar(bgcolor=PANEL, on_change=nav_change, destinations=[
        ft.NavigationBarDestination(icon=ft.Icons.AUTO_FIX_HIGH, label="Polish"),
        ft.NavigationBarDestination(icon=ft.Icons.STYLE, label="Collection"),
        ft.NavigationBarDestination(icon=ft.Icons.SETTINGS, label="Settings")])
    page.add(ft.SafeArea(body, expand=True))
    splash_secs = float(os.environ.get("GOODEYE_SPLASH_SECONDS", "3.3"))
    if splash_secs > 0:
        page.padding = 0
        show(ft.Container(ft.Image(src="splash.webp", fit=ft.BoxFit.COVER, gapless_playback=True),
                          expand=True, bgcolor="#08090E", alignment=ft.Alignment(0, 0)))
        await asyncio.sleep(splash_secs)
        page.padding = 16
    page.navigation_bar = nav_bar
    show(home_screen())


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")
