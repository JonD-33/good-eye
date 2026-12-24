"""Good Eye app screens (Flet). Android first: everything fits a narrow phone."""
from __future__ import annotations
import asyncio
import flet as ft
from goodeye import session, filters, rarity, polish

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
    state = {"paths": [], "opts": session.Options(), "cards": [], "i": 0}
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
        count.value = f"{len(state['paths'])} photos to polish"
        bank.controls = [ft.Image(src=p, fit=ft.BoxFit.COVER, border_radius=10) for p in state["paths"][:12]]
        page.update()

    home = ft.Column(scroll=ft.ScrollMode.AUTO, spacing=14, controls=[
        ft.Row([ft.Image(src="icon.png", width=40, height=40), ft.Text("Good Eye", size=24, weight=ft.FontWeight.BOLD, color=TXT)]),
        ft.Row([count, ft.TextButton("Change", on_click=pick)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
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
        color = TIER_COLOR[c.tier]
        card_box.content = ft.Container(
            ft.Column([
                ft.Row([ft.Text(c.tier.upper(), color=color, size=22, weight=ft.FontWeight.BOLD), stars(c.stars)],
                       alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Container(ft.Image(src=str(c.output), fit=ft.BoxFit.COVER, border_radius=14),
                             on_click=lambda e, p=c.output: open_photo(p), height=300),
                ft.Text("Tap photo to open", color=SUB, size=12),
                ft.Row([ft.Text(str(c.after), size=40, weight=ft.FontWeight.BOLD, color=TXT),
                        ft.Text(f"score  (+{c.after - c.before} from {c.before})", color=SUB)]),
                ft.Column([ft.Text(f"• {what}: {why}", color=TXT, size=13) for what, why in c.changes[:4]]),
            ], spacing=10),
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
        o.settings = polish.Settings(strength=list(strength.selected)[0])
        o.filter_strength = filter_strength.value / 100
        show(working)
        loop = asyncio.get_running_loop()

        def prog(i, n, card):
            ring.value = i / n; working_text.value = f"{i} of {n}"
            loop.call_soon_threadsafe(page.update)
        state["cards"] = await asyncio.to_thread(session.run, state["paths"], o, prog)
        state["i"] = 0
        show(reveal); show_card()

    def home_screen():
        return ft.Column([home, big_button("Polish photos", start, "Your originals stay untouched")],
                         expand=True, spacing=10)

    page.add(ft.SafeArea(body, expand=True))
    show(home_screen())


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")
