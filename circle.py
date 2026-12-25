"""The card circle: polished photos as cards on a tilted ring you can turn.

Swipe to turn it, tap a side card to bring it round, tap the front card to open it full screen,
then tap its photo to see the photo itself. Built only from moves Flet can animate:
each card slides, scales, squashes sideways and fades.
"""
from __future__ import annotations
import asyncio
import math
import os
import random
import tempfile
import flet as ft
import flet.canvas as cv
from PIL import Image

PREVIEW_PX = 1440     # cards show a smaller copy, still sharp on a high definition screen, and light on memory


def preview_of(path):
    """A small copy of a polished photo for its card (the full photo opens when you tap it)."""
    path = str(path)
    folder = os.path.join(tempfile.gettempdir(), "goodeye_previews"); os.makedirs(folder, exist_ok=True)
    out = os.path.join(folder, f"{abs(hash((path, os.path.getmtime(path) if os.path.exists(path) else 0)))}.jpg")
    if not os.path.exists(out):
        try:
            with Image.open(path) as im:
                im.thumbnail((PREVIEW_PX, PREVIEW_PX)); im.convert("RGB").save(out, quality=88)
        except Exception:
            return path
    return out

TXT = "#ECEEF5"; SUB = "#969CB2"; PANEL = "#151720"
from goodeye import cardbacks
PLATE = cardbacks.hexc(cardbacks.PLATE[:3], cardbacks.PLATE[3])


def card_bg(name=None):
    """Container settings for the inside of a card, from the back picked in Settings (indigo by default)."""
    cols = cardbacks.colors(name)
    if cols is None:                            # Clear: a light frosted tint, the app shows through
        return {"bgcolor": "#1FFFFFFF"}
    return {"gradient": ft.LinearGradient(begin=ft.Alignment(0, -1), end=ft.Alignment(0, 1),
                                          colors=[cardbacks.hexc(c) for c in cols])}


CARD_BG = card_bg()["gradient"]


def strip(content, k=1, alpha="D0", fade=40, pad=None):
    """A black strip behind card text that fades out to the right, so text reads on every card back.
    It starts solid at the left; the header uses it pitch black."""
    return ft.Container(content, gradient=ft.LinearGradient(
                            begin=ft.Alignment(-1, 0), end=ft.Alignment(1, 0),
                            colors=[f"#{alpha}000000", f"#{alpha}000000", "#00000000"], stops=[0.0, 0.72, 1.0]),
                        padding=pad if pad is not None else ft.Padding.only(left=8 * k, top=3 * k, bottom=3 * k,
                                                                             right=fade * k))


def fade_strip(content, k=1, alpha="D2", pad=None):
    """A black strip that fades out at both ends, for the BONUS list at the right of the card."""
    return ft.Container(content, gradient=ft.LinearGradient(
                            begin=ft.Alignment(-1, 0), end=ft.Alignment(1, 0),
                            colors=["#00000000", f"#{alpha}000000", f"#{alpha}000000", "#00000000"],
                            stops=[0.0, 0.1, 0.82, 1.0]),
                        padding=pad if pad is not None else ft.Padding.only(left=10 * k, top=1 * k, bottom=1 * k,
                                                                             right=20 * k))


def label(n):
    """A bonus part as it reads on a card: first letter capital, and the app's name always "Good Eye"."""
    n = str(n).replace("good eye", "Good Eye")
    return n[:1].upper() + n[1:]


def bonus_block(parts, k=1, size=14.5, minus=None):
    """BONUS +N in darker green, a thin line exactly as wide as that text, and the parts under it in
    lighter green. The parts always add up to N."""
    total = sum(p for p, _ in parts)
    # The line is an underline of BONUS +N, so it is always the width of that text and nothing else.
    # The text itself is drawn as a shadow lifted a few points, which leaves a small gap above the line.
    lift = 4 * k
    head = ft.Text(f"BONUS +{total}", size=size * 1.35 * k, weight=ft.FontWeight.W_800,
                   style=ft.TextStyle(color="#00000000", decoration=ft.TextDecoration.UNDERLINE,
                                      decoration_color="#34C869", decoration_thickness=2.2,
                                      shadow=ft.BoxShadow(color="#34C869", offset=ft.Offset(0, -lift),
                                                          blur_radius=0)))
    rows = [fade_strip(head, k, alpha="E0", pad=ft.Padding.only(left=10 * k, top=lift + 1 * k, bottom=2 * k,
                                                                 right=22 * k))]
    rows.append(ft.Container(height=3 * k))
    room = max(2, 6 - len(minus or []))        # keep the card tidy; the hidden parts still count
    if len(parts) > room:
        parts = parts[:room - 1] + [(sum(p for p, _ in parts[room - 1:]), f"from {len(parts) - room + 1} more")]
    # Two straight columns: the +numbers right-aligned on their last digit, one fixed gap, then the words,
    # so every line's first capital starts at the same spot.
    minus = [tuple(x) for x in (minus or [])]
    num_w = (max(len(f"+{p}") for p, _ in parts + minus) * 0.64 + 0.1) * size * k
    def part_row(p, n, sign="+", colour="#B8FFD0"):
        return ft.Row([ft.Container(ft.Text(f"{sign}{p}", size=size * k, weight=ft.FontWeight.BOLD, color=colour,
                                            text_align=ft.TextAlign.RIGHT, no_wrap=True),
                                    width=num_w, alignment=ft.Alignment(1, 0)),
                       ft.Text(label(n), size=size * k, weight=ft.FontWeight.BOLD, color=colour, no_wrap=True)],
                      spacing=0.45 * size * k, tight=True)
    rows += [fade_strip(part_row(p, n), k) for p, n in parts]
    rows += [fade_strip(part_row(p, n, "\u2212", "#FF9A9A"), k) for p, n in minus]    # points off, in red
    return ft.Column(rows, spacing=1 * k, tight=True, horizontal_alignment=ft.CrossAxisAlignment.START)


def plate(content, k=1, pad=None):
    """Older name for strip()."""
    return strip(content, k, pad=pad)
SILVER = ["#8E929E", "#F4F5F8", "#A9ADB8", "#FFFFFF", "#7D818C", "#D9DCE3"]
SPEED = 450   # ms for one turn
PEARL = ["#FFFFFF", "#FFC4E4", "#C4FFE8", "#D6C6FF", "#BEEAFF", "#FFFFFF"]     # Diamond shimmer
SHINE = ["#C8CCD6", "#FFFFFF", "#A0A5B2", "#FFFFFF", "#D2D6DE"]                 # Masterpiece silver
ELITE_GLOW = {"Diamond": ["#B3FFFFFF"], "Masterpiece": ["#FF8C6CFF", "#E626C6FA", "#99FFFFFF"]}   # Masterpiece glows strongest


def tier_name(tier, color, size):
    """The tier's name: plain colour, or for Diamond and Masterpiece the elite look
    (pearly or white letters, a black felt-tip edge and a glow)."""
    if tier not in ELITE_GLOW:
        return ft.Text(tier.upper(), color=color, size=size, weight=ft.FontWeight.BOLD, no_wrap=True)
    glow = ft.BoxShadow(blur_radius=size * 0.6, color=ELITE_GLOW[tier][0])
    edge = ft.Text(tier.upper(), size=size, weight=ft.FontWeight.BOLD, no_wrap=True,
                   style=ft.TextStyle(foreground=ft.Paint(color="black", stroke_width=size * 0.22,
                                                          style=ft.PaintingStyle.STROKE,
                                                          stroke_join=ft.StrokeJoin.ROUND)))
    if tier == "Diamond":
        fill = ft.Text(tier.upper(), size=size, weight=ft.FontWeight.BOLD, no_wrap=True,
                       style=ft.TextStyle(shadow=glow, foreground=ft.Paint(gradient=ft.PaintLinearGradient(
                           (0, 0), (size * 5, size), PEARL))))
    else:
        fill = ft.Text(tier.upper(), size=size, weight=ft.FontWeight.BOLD, no_wrap=True, color="white",
                       style=ft.TextStyle(shadow=[ft.BoxShadow(blur_radius=size * 0.7, color=c) for c in ELITE_GLOW[tier]]))
    return ft.Stack([edge, fill])


def tier_frame(tier, color, k, content=None, **kw):
    """A container whose edge is the tier colour; Diamond and Masterpiece get a shimmering edge and a glow."""
    if tier in ELITE_GLOW:
        kw["gradient"] = ft.LinearGradient(begin=ft.Alignment(-1, -1), end=ft.Alignment(1, 1),
                                           colors=PEARL if tier == "Diamond" else SHINE)
        big = tier == "Masterpiece"
        kw["shadow"] = [ft.BoxShadow(blur_radius=(30 if big else 18) * k, spread_radius=(4 if big else 1) * k, color=c)
                        for c in ELITE_GLOW[tier]]
    else:
        kw["bgcolor"] = color
    return ft.Container(content, **kw)


def kept_badge(k):
    return ft.Container(ft.Row([ft.Icon(ft.Icons.CHECK, color="#3CD282", size=14 * k),
                                ft.Text("Saved", color="#3CD282", size=12 * k, weight=ft.FontWeight.BOLD)],
                               spacing=3 * k, tight=True),
                        bgcolor="#14462E", border=ft.Border.all(1.5, "#3CD282"), border_radius=20 * k,
                        padding=ft.Padding.symmetric(vertical=2 * k, horizontal=8 * k))


def card_face(c, st, tier_color, width, on_photo=None, big=False):
    """The front of one card. `width` sets every size so the card looks the same at any scale."""
    k = width / 320
    color = tier_color.get(c.tier, SUB) if st.rarities else SUB
    if st.rarities:
        head = strip(ft.Row([tier_name(c.tier, color, 21 * k),
                             ft.Row([ft.Icon(ft.Icons.STAR, color="white", size=16 * k) for _ in range(c.stars)],
                                    spacing=0)], spacing=8 * k, tight=True), k, alpha="FF", fade=56,
                     pad=ft.Padding.only(left=20 * k, top=6 * k, bottom=6 * k, right=56 * k))
    else:                                        # rarities off: no tier, so a plain "Your photo" label
        head = strip(ft.Text("Your photo", color="#C8CCDA", size=14 * k, no_wrap=True), k, alpha="FF",
                     pad=ft.Padding.only(left=20 * k, top=6 * k, bottom=6 * k, right=40 * k))
    if getattr(c, "burst_size", 1) > 1:          # near-same shots: the best one says so
        best = c.best_of_burst
        badge = ft.Container(ft.Text(f"Best of {c.burst_size}" if best else f"1 of {c.burst_size} alike",
                                     size=11 * k, weight=ft.FontWeight.BOLD, color="#1A1406" if best else SUB),
                             bgcolor="#FFC440" if best else "#262A3A",
                             padding=ft.Padding.symmetric(vertical=2 * k, horizontal=7 * k))
        head = ft.Row([head, badge], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
    if getattr(c, "kept", False):                  # saved cards say so, top right
        head = ft.Row([head, kept_badge(k)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
    tier = c.tier if st.rarities else ""
    inner_photo = ft.Container(
        image=ft.DecorationImage(src=preview_of(c.output), fit=ft.BoxFit.COVER),
        height=width * 0.64, on_click=on_photo)       # a little shorter, to give the BONUS list room
    if big:
        inner_photo.content = ft.Container(ft.Text("Tap photo to open", color="white", size=12),
                                           bgcolor="#B30A0C14", padding=ft.Padding.symmetric(vertical=4, horizontal=10))
        inner_photo.alignment = ft.Alignment(1, 1); inner_photo.padding = 8
    photo = inner_photo                          # the photo sits straight on the card, no coloured outline
    ring = 84 * k                                # score in a ring of the tier colour, at the left
    score_ring = tier_frame(tier, color, k,
                            ft.Container(ft.Column([ft.Text("SCORE", size=12 * k, weight=ft.FontWeight.BOLD,
                                                            color="#E0DEF0"),
                                                    ft.Text(str(c.after), size=30 * k, weight=ft.FontWeight.BOLD,
                                                            color=TXT)],
                                                   spacing=-4 * k, tight=True,
                                                   horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                                   alignment=ft.MainAxisAlignment.CENTER),
                                         bgcolor="#0A0916", border_radius=ring, alignment=ft.Alignment(0, 0)),
                            width=ring, height=ring, border_radius=ring, padding=6 * k)
    parts = [tuple(x) for x in (getattr(c, "parts", None) or [])]
    right = ft.Container(bonus_block(parts, k, minus=getattr(c, "minus", None)) if parts else None, expand=True,
                         alignment=ft.Alignment(0, 0))             # centred between the ring and the card's right edge
    score = ft.Row([score_ring, right], alignment=ft.MainAxisAlignment.START, spacing=0,
                   vertical_alignment=ft.CrossAxisAlignment.CENTER)
    tip_on = st.shooting_tips and getattr(c, "tip", None)
    keep = 4 if big else (1 if tip_on else 2)
    line_pad = ft.Padding.only(left=20 * k, top=3 * k, bottom=3 * k, right=40 * k)
    lines = [strip(ft.Text(f"• {what}: {why}", color=TXT, size=12.5 * k, no_wrap=not big,
                           overflow=None if big else ft.TextOverflow.ELLIPSIS), k, pad=line_pad)
             for what, why in c.changes[:keep]]
    if tip_on and not big:                      # one line of the tip on the card; the full tip opens with it
        lines.append(strip(ft.Row([ft.Icon(ft.Icons.LIGHTBULB, color="#FFC440", size=14 * k),
                                   ft.Text(c.tip, color="#FFD98A", size=12 * k, no_wrap=True,
                                           overflow=ft.TextOverflow.ELLIPSIS, expand=True)], spacing=4 * k), k,
                           pad=line_pad))
    extra = []
    if big and c.after > c.before:                # how much Good Eye's polish added
        extra.append(strip(ft.Text(f"Polish added +{c.after - c.before} (it was {c.before} before)", color="#C8F5DA",
                                   size=13, weight=ft.FontWeight.W_600), 1))
    if big and getattr(c, "golden_hour", None):
        extra.append(ft.Container(ft.Text("Golden hour", color="#FFC440", size=13, weight=ft.FontWeight.W_600),
                                  bgcolor="#14100A", padding=ft.Padding.symmetric(vertical=4, horizontal=10)))
    if big and getattr(c, "finds", None):        # what earned points
        from goodeye.grading import POINTS as BONUS
        chips = [ft.Container(ft.Text(f + (f"  +{BONUS[f]}" if f in BONUS else ""), size=12, color="#C8F5DA"),
                              bgcolor="#173527", padding=ft.Padding.symmetric(vertical=3, horizontal=8))
                 for f in c.finds]
        extra.append(strip(ft.Column([ft.Text("What scored well", color=TXT, size=13, weight=ft.FontWeight.W_600),
                                      ft.Row(chips, wrap=True, spacing=6, run_spacing=6)], spacing=6),
                           k, pad=ft.Padding.all(8)))
    tips = getattr(c, "tips", None) or ([c.tip] if getattr(c, "tip", None) else [])
    if big and st.shooting_tips and tips:
        extra.append(ft.Container(ft.Column([ft.Text("How to make it even better", color=TXT, size=13,
                                                     weight=ft.FontWeight.W_600),
                                             *[ft.Row([ft.Icon(ft.Icons.LIGHTBULB, color="#FFC440", size=16),
                                                       ft.Text(t, color=SUB, size=13, expand=True)], spacing=6,
                                                      vertical_alignment=ft.CrossAxisAlignment.START)
                                               for t in tips[:3]]], spacing=6),
                                  bgcolor="#222434", padding=10))
    pad = lambda x: ft.Container(x, padding=ft.Padding.only(left=14 * k))   # the strips reach the card's left edge
    inner = ft.Container(ft.Column([head, pad(photo), pad(score), *lines, *[pad(x) for x in extra]],
                                   spacing=8 * k, tight=True),
                         padding=ft.Padding.only(top=14 * k, bottom=14 * k, right=14 * k),
                         **card_bg(getattr(st, "card_back", None)))
    return inner


def silver_frame(content, width, height, edge=None):
    """Bold silver edge with square corners; the gradient moves to make a gleam run round it."""
    return ft.Container(content, width=width, height=height, padding=edge if edge is not None else width * 0.028,
                        gradient=ft.LinearGradient(begin=ft.Alignment(-1, -1), end=ft.Alignment(1, 1), colors=SILVER),
                        animate=ft.Animation(1400, ft.AnimationCurve.EASE_IN_OUT))


class CardCircle:
    def __init__(self, page, cards, settings, tier_color, open_photo, on_summary, width=None, on_hold=None,
                 height=None):
        self.page, self.cards, self.st, self.tc = page, cards, settings, tier_color
        self.open_photo, self.on_summary, self.on_hold = open_photo, on_summary, on_hold
        self.n = len(cards)
        W = width or (page.width if isinstance(getattr(page, "width", None), (int, float)) and page.width else 400)
        W = min(W, 520)
        self.W = W
        # Same shape as the approved ring (anim-card-circle-6): a big front card about 59% of the screen wide,
        # a tilted ring wider than the screen so the side cards peek in from the edges, and card backs showing
        # at the top in the gaps. The whole ring is about 2 card-widths tall, so on a short screen the cards
        # shrink to fit and never slip under the buttons.
        self.cw = W * 0.59
        if isinstance(height, (int, float)) and height > 0:
            self.cw = max(150, min(self.cw, (height - 16) / 1.975))
        self.ch = self.cw * 1.5
        self.R = self.cw * 1.31                   # 420 on the 320-wide cards of the mockup
        self.lift = self.cw * 0.44                # how much higher the back of the ring sits
        self.slots = max(self.n, 7)               # a small batch still fills a ring of 7, with card backs behind
        self.H = self.cw * 1.975 + 16
        self.cx = W / 2; self.cy = self.cw * 1.165 + 8
        self.pos = 0
        self.spread = 0.0
        self.faces, self.backs, self.boxes, self.dims = [], [], [], []
        for i, c in enumerate(cards):
            face = silver_frame(card_face(c, settings, tier_color, self.cw * 0.944), self.cw, self.ch)
            back = ft.Image(src="card_back.png", width=self.cw, height=self.ch, fit=ft.BoxFit.FILL)
            dim = ft.Container(width=self.cw, height=self.ch, bgcolor="#0A0A16", opacity=0,
                               animate_opacity=ft.Animation(SPEED, ft.AnimationCurve.EASE_IN_OUT))
            box = ft.Container(ft.Stack([face, dim], width=self.cw, height=self.ch), key=f"card{i}",
                               width=self.cw, height=self.ch,
                               animate_position=ft.Animation(SPEED, ft.AnimationCurve.EASE_IN_OUT),
                               animate_scale=ft.Animation(SPEED, ft.AnimationCurve.EASE_IN_OUT),
                               on_click=lambda e, i=i: self.tap(i),
                               on_long_press=lambda e, i=i: self.hold(i))
            self.faces.append(face); self.backs.append(back); self.boxes.append(box); self.dims.append(dim)
        # card backs that fill the far side of the ring when a batch has fewer than 7 photos (not tappable)
        self.extra = []
        for k in range(self.slots - self.n):
            back = ft.Image(src="card_back.png", width=self.cw, height=self.ch, fit=ft.BoxFit.FILL)
            dim = ft.Container(width=self.cw, height=self.ch, bgcolor="#0A0A16", opacity=0.3)
            self.extra.append(ft.Container(ft.Stack([back, dim], width=self.cw, height=self.ch),
                                           width=self.cw, height=self.ch, ignore_interactions=True,
                                           animate_position=ft.Animation(SPEED, ft.AnimationCurve.EASE_IN_OUT),
                                           animate_scale=ft.Animation(SPEED, ft.AnimationCurve.EASE_IN_OUT)))
        self.glow = ft.Container(width=self.cw * 1.1, height=self.ch * 1.05, left=self.cx - self.cw * 0.55,
                                 top=self.cy - self.ch * 0.525, border_radius=self.cw,
                                 shadow=ft.BoxShadow(blur_radius=90, spread_radius=10, color="#557C5CFF"),
                                 animate=ft.Animation(SPEED, ft.AnimationCurve.EASE_IN_OUT))
        self.sparks = [ft.Icon(ft.Icons.AUTO_AWESOME, color="white", size=18, opacity=0,
                               animate_opacity=ft.Animation(700, ft.AnimationCurve.EASE_IN_OUT))
                       for _ in range(8)]
        self.spark_boxes = [ft.Container(s, left=0, top=0) for s in self.sparks]
        # a glowing track round the ring, with glitter streaming along it while the ring turns
        self.ty, self.tr = self.cy + self.cw * 0.44, self.cw * 0.47
        track = [cv.Oval(self.cx - self.R, self.ty - self.tr, self.R * 2, self.tr * 2,
                         paint=ft.Paint(color=c, stroke_width=w, style=ft.PaintingStyle.STROKE))
                 for c, w in (("#2E9682FF", 9), ("#5A9682FF", 4), ("#C8B4A0FF", 1.5))]
        self.track = cv.Canvas(track, width=W, height=self.H, left=0, top=0, opacity=0,
                               animate_opacity=ft.Animation(400, ft.AnimationCurve.EASE_OUT))
        self.trail = []
        for k in range(26):
            q = k / 26 * 2 * math.pi
            ic = ft.Icon(ft.Icons.AUTO_AWESOME, size=8 + (k * 7) % 12,
                         color=["#FFF0BE", "#C8E6FF", "white", "#D2B4FF"][k % 4], opacity=0,
                         animate_opacity=ft.Animation(300, ft.AnimationCurve.EASE_OUT))
            self.trail.append(ft.Container(ic, left=self.cx + math.sin(q) * self.R - 8,
                                           top=self.ty + math.cos(q) * self.tr - 8,
                                           animate_position=ft.Animation(SPEED, ft.AnimationCurve.EASE_IN_OUT)))
        self.stack = ft.Stack([self.glow, self.track, *self.trail, *self.extra, *self.boxes, *self.spark_boxes],
                              width=W, height=self.H, clip_behavior=ft.ClipBehavior.NONE)
        self.dots = ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=6)
        self.view = ft.Column([
            ft.Text("You have a Good Eye", size=22, weight=ft.FontWeight.BOLD, color=TXT,
                    text_align=ft.TextAlign.CENTER),
            ft.GestureDetector(content=self.stack, on_horizontal_drag_start=self.drag_start,
                               on_horizontal_drag_update=self.drag_move, on_horizontal_drag_end=self.swipe),
            self.dots,
            ft.Text("Swipe to turn. Tap the front card to open it, hold it to save or delete.", color=SUB, size=12,
                    text_align=ft.TextAlign.CENTER),
            ft.Text("Cards you don't save are deleted when you leave.", color="#FFC440", size=12,
                    text_align=ft.TextAlign.CENTER),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6, scroll=ft.ScrollMode.AUTO, expand=True)
        self.layout(first=True)
        self._task = None

    # ---------- placing the cards on the ring ----------
    def place(self, d, box):
        """Puts a card d slots from the front: x, y, size and which side faces you. Returns its depth."""
        a = d * 2 * math.pi / self.slots
        z = math.cos(a)
        k = self.spread                            # 0: piled up in the middle, 1: the full ring (it fans out on arrival)
        x = self.cx + math.sin(a) * self.R * (1.0 if z > 0 else 1.0 + 0.12 * (-z)) * k   # back of the ring is narrower
        y = self.cy - (1 - z) * self.lift * k      # tilted ring: back of the circle higher, front lower
        box.left = x - self.cw / 2; box.top = y - self.ch / 2
        box.scale = (0.38 + 0.62 * ((z + 1) / 2) ** 2) * (0.3 + 0.7 * k)   # back cards smaller, front card full size
        return z

    def offset(self, i):
        """How many slots card i sits from the front, from -n/2 up."""
        return (round(i - self.pos) + self.n // 2) % self.n - self.n // 2

    def layout(self, first=False):
        order = []
        used = set()
        for i, box in enumerate(self.boxes):
            d = self.offset(i); used.add(d)
            z = self.place(d, box)
            facing = z > -0.05
            box.content.controls[0] = self.faces[i] if facing else self.backs[i]
            self.dims[i].opacity = 0 if z > 0.97 else min(0.85 if facing else 0.3, 0.6 * max(0, 1 - z) ** 0.7)
            order.append((z, box))
        if self.extra:                             # fill the far side of the ring with card backs
            half = self.slots // 2
            free = [d for d in sorted(range(-half, half + 1), key=lambda d: -abs(d)) if d not in used and abs(d) >= 2]
            for d, box in zip(free, self.extra):
                z = self.place(d, box); box.visible = True
                order.append((z - 0.001, box))
            for box in self.extra[len(free):]:
                box.visible = False
        order.sort(key=lambda t: t[0])
        self.stack.controls = [self.glow, self.track] + self.trail + [b for _, b in order] + self.spark_boxes
        front = self.front()
        c = self.cards[front]
        col = self.tc.get(c.tier, "#7C5CFF") if self.st.rarities else "#7C5CFF"
        self.glow.shadow = ft.BoxShadow(blur_radius=90, spread_radius=10, color=ft.Colors.with_opacity(0.45, col))
        if self.n <= 12:   # a batch is at most 10, so this is the normal case
            self.dots.controls = [ft.Container(width=22 if k == front else 10, height=5,
                                               bgcolor="#26C6FA" if k == front else "#3C4054") for k in range(self.n)]
        else:                           # too many for dots: say where you are instead
            self.dots.controls = [ft.Text(f"{front + 1} of {self.n}", color=SUB, size=13)]

    def front(self):
        return round(self.pos) % self.n

    def hold(self, i):
        if self.on_hold:
            self.on_hold(self.cards[i], i)

    def refresh_card(self, i):
        """Redraws one card face, for example after it's saved."""
        self.faces[i] = silver_frame(card_face(self.cards[i], self.st, self.tc, self.cw * 0.944), self.cw, self.ch)
        self.layout()
        try:
            self.page.update()
        except Exception:
            pass

    # ---------- moving ----------
    def turn(self, d):
        if self.n < 2:
            return
        self.pos += d
        self.layout()
        self.track.opacity = 1
        for k, tb in enumerate(self.trail):      # glitter flows round in the turning direction
            q = k / len(self.trail) * 2 * math.pi - self.pos * 2 * math.pi / self.slots * 1.6
            tb.left = self.cx + math.sin(q) * self.R - 8
            tb.top = self.ty + math.cos(q) * self.tr - 8
            tb.content.opacity = 1 if math.cos(q) > -0.3 else 0.45
        self.page.update()
        try:
            self.page.run_task(self._fade_trail)
        except Exception:
            pass

    async def _fade_trail(self):
        await asyncio.sleep(SPEED / 1000)
        for tb in self.trail:
            tb.content.opacity = 0
        self.track.opacity = 0
        self.page.update()

    def drag_start(self, e):
        self._dx = 0.0

    def drag_move(self, e):
        d = getattr(e, "primary_delta", None)
        if d is None:
            ld = getattr(e, "local_delta", None)
            d = getattr(ld, "x", 0) if ld is not None else 0
        self._dx = getattr(self, "_dx", 0.0) + (d or 0)

    def swipe(self, e):
        """A flick or a slow drag both turn the circle one card."""
        v = getattr(e, "primary_velocity", None) or getattr(e, "velocity_x", None) or 0
        dx = getattr(self, "_dx", 0.0); self._dx = 0.0
        if v:
            self.turn(1 if v < 0 else -1)
        elif abs(dx) > 40:
            self.turn(1 if dx < 0 else -1)

    def tap(self, i):
        f = self.front()
        if i == f:
            self.open_card(i); return
        d = (i - f) % self.n
        self.turn(d if d <= self.n // 2 else d - self.n)

    # ---------- full screen card, then full screen photo ----------
    def open_card(self, i):
        c = self.cards[i]
        w = min(self.W, 520) - 24
        big = silver_frame(card_face(c, self.st, self.tc, w * 0.944, on_photo=lambda e, p=c.output: self.open_photo(p),
                                     big=True), w, None)
        self.page.views.append(ft.View(route="/card", bgcolor="#0B0C11", padding=12, controls=[
            ft.Row([ft.TextButton("‹ Back to the circle", on_click=lambda e: self.close_card())]),
            ft.Column([big], scroll=ft.ScrollMode.AUTO, expand=True,
                      horizontal_alignment=ft.CrossAxisAlignment.CENTER)]))
        self.page.update()

    def close_card(self):
        if len(self.page.views) > 1 or (self.page.views and self.page.views[-1].route == "/card"):
            self.page.views.pop(); self.page.update()

    # ---------- sparkle and gleam ----------
    async def shine(self):
        """Runs while the circle is on screen: twinkling sparkles round the front card and a gleam on its edge."""
        flip = False
        while True:
            f = self.front(); box = self.boxes[f]
            for s, sb in zip(self.sparks, self.spark_boxes):
                side = random.randrange(4); u = random.uniform(-0.5, 0.5)
                ux, uy = [(u, -0.5), (0.5, u), (u, 0.5), (-0.5, u)][side]
                sb.left = self.cx + ux * self.cw - 9; sb.top = self.cy + uy * self.ch - 9
                s.size = random.choice([12, 16, 20, 26])
                s.color = random.choice(["white", "#FFF0BE", "#C8E6FF"])
                s.opacity = random.choice([0, 0.6, 1, 1])
            flip = not flip
            g = self.faces[f].gradient
            g.begin, g.end = (ft.Alignment(1, 1), ft.Alignment(-1, -1)) if flip else (ft.Alignment(-1, -1), ft.Alignment(1, 1))
            try:
                self.page.update()
            except Exception:
                return
            await asyncio.sleep(0.7)

    async def fan_out(self):
        """The cards arrive piled up in the middle and spread out into the ring, as in the animation."""
        await asyncio.sleep(0.25)
        self.spread = 1.0
        self.layout()
        try:
            self.page.update()
        except Exception:
            return
        await self.shine()

    def start(self):
        try:
            self._task = self.page.run_task(self.fan_out); return
        except Exception:
            pass
        self.spread = 1.0; self.layout()
        try:
            self._task = self.page.run_task(self.shine)
        except Exception:
            self._task = None
