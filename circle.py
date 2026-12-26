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


def guided(c):
    """The card's photo with its framing guides drawn on, or the plain photo when it earned none."""
    from goodeye import guides
    try:
        return guides.guided_copy(c.output, getattr(c, "guides", None))
    except Exception:
        return str(c.output)


def preview_of(path):
    """A small copy of a polished photo for its card (the full photo opens when you tap it), as JPEG bytes:
    bytes show the same on a phone, on Windows and in a browser, where a file path doesn't always."""
    p = _preview_file(path)
    try:
        with open(p, "rb") as fh:
            return fh.read()
    except Exception:
        return p


def _preview_file(path):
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
    minus = None                                # Good Eye never shows points off (older saved cards may carry some)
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
    ph_h = width * 0.64                          # in the circle: a little shorter, to give the BONUS list room
    if big:                                      # the open card shows the whole photo in its real shape
        try:
            from PIL import Image as _I
            with _I.open(c.output) as im_:
                w_, h_ = im_.size
                if im_.getexif().get(274) in (5, 6, 7, 8):     # taken sideways: the phone turns it upright
                    w_, h_ = h_, w_
            ph_h = width * h_ / w_
        except Exception:
            pass
    inner_photo = ft.Container(
        image=ft.DecorationImage(src=preview_of(guided(c)), fit=ft.BoxFit.COVER),
        height=ph_h, on_click=on_photo)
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


def silver_colors(p=None):
    """Brushed silver as gradient bands (the same bands as the circle's frame), with a bright glint at p (0 to 1)
    when the frame is gleaming."""
    cols, stops = [], []
    for j in range(25):
        u = j / 24
        v = 150 + 70 * math.sin(u * 18) + 35 * math.sin(u * 47 + 1) + 25
        if p is not None:
            v += 150 * math.exp(-((u - p) / 0.05) ** 2)
        v = int(max(90, min(255, v)))
        cols.append(f"#{int(v * .97):02X}{int(v * .98):02X}{v:02X}"); stops.append(u)
    return cols, stops


def silver_frame(content, width, height, edge=None):
    """Bold brushed-silver edge with square corners; glinting() runs the light round it."""
    cols, stops = silver_colors()
    return ft.Container(content, width=width, height=height, padding=edge if edge is not None else width * 0.028,
                        gradient=ft.LinearGradient(begin=ft.Alignment(-1, -1), end=ft.Alignment(1, 1), colors=cols,
                                                   stops=stops))


def glinting(frame, tall=False):
    """A silver frame with the light running round its edge and the shine sweeping across, as in the animation.
    The light is one picture that plays by itself, so the phone animates it with no work from the app."""
    glint = ft.Container(ft.Image(src="ring/gleam_tall.webp" if tall else "ring/gleam.webp", fit=ft.BoxFit.FILL,
                                  gapless_playback=True),
                         left=0, top=0, right=0, bottom=0, ignore_interactions=True)
    return ft.Stack([frame, glint])


_CARD_PICS = {}


def card_picture_file(c, st, aspect=None, width=1080):
    """The whole card drawn as a picture (JPEG bytes, kept while the app runs), with its photo's box on the card
    (0 to 1). Pictures keep their size and layout on every phone, which widgets don't always do, and bytes
    show the same on a phone, on Windows and in a browser."""
    import io
    from goodeye import cardimage
    tier = c.tier if st.rarities else "Quartz"
    key = (str(c.output), os.path.getmtime(c.output) if os.path.exists(str(c.output)) else 0, tier, c.after,
           repr(getattr(c, "parts", None)), repr(getattr(c, "guides", None)), aspect, width,
           getattr(st, "card_back", None))
    if key not in _CARD_PICS:
        im = cardimage.render(guided(c), tier, c.after, c.before, None, width, back=getattr(st, "card_back", None),
                              parts=getattr(c, "parts", None), changes=list(getattr(c, "changes", None) or [])[:3],
                              aspect=aspect)
        box = im.info.get("photo_box", (0.08, 0.06, 0.84, 0.5))
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=90)
        if len(_CARD_PICS) > 24:
            _CARD_PICS.clear()
        _CARD_PICS[key] = (buf.getvalue(), im.width, im.height, box)
    return _CARD_PICS[key]


def card_picture(c, st, width, on_photo=None, on_card=None, aspect=None, hint=True):
    """A card as one picture at an exact size, with the light running round its silver edge. Tapping the photo
    opens it full screen; tapping anywhere else on the card calls on_card (to open the card close up)."""
    src, pw, ph, (bx, by, bw, bh) = card_picture_file(c, st, aspect)
    H = width * ph / pw
    layers = [ft.Container(ft.Image(src=src, width=width, height=H, fit=ft.BoxFit.FILL, gapless_playback=True),
                           width=width, height=H, left=0, top=0, on_click=on_card)]
    glint = ft.Image(src="ring/gleam_tall.webp" if H > width * 1.2 else "ring/gleam.webp", width=width, height=H,
                     fit=ft.BoxFit.FILL, gapless_playback=True)
    layers.append(ft.Container(glint, width=width, height=H, left=0, top=0, ignore_interactions=True))
    zone = ft.Container(width=width * bw, height=H * bh, left=width * bx, top=H * by, on_click=on_photo,
                        alignment=ft.Alignment(1, 1), padding=8)
    if hint and on_photo:
        zone.content = ft.Container(ft.Text("Tap photo to open", color="white", size=12), bgcolor="#B30A0C14",
                                    padding=ft.Padding.symmetric(vertical=4, horizontal=10))
    layers.append(zone)
    return ft.Stack(layers, width=width, height=H)


def card_extras(c, st):
    """What goes under an open card: golden hour, what scored well and how to make it even better."""
    extra = []
    if getattr(c, "golden_hour", None):
        extra.append(ft.Container(ft.Text("Golden hour", color="#FFC440", size=13, weight=ft.FontWeight.W_600),
                                  bgcolor="#14100A", padding=ft.Padding.symmetric(vertical=4, horizontal=10)))
    parts = [tuple(x) for x in (getattr(c, "parts", None) or [])]
    if parts:
        chips = [ft.Container(ft.Text(f"{n[:1].upper() + n[1:]}  +{p}", size=12, color="#C8F5DA"), bgcolor="#173527",
                              padding=ft.Padding.symmetric(vertical=3, horizontal=8)) for p, n in parts]
        extra.append(ft.Container(ft.Column([ft.Text("What scored well", color=TXT, size=13, weight=ft.FontWeight.W_600),
                                             ft.Row(chips, wrap=True, spacing=6, run_spacing=6)], spacing=6),
                                  bgcolor="#151720", padding=10))
    tips = getattr(c, "tips", None) or ([c.tip] if getattr(c, "tip", None) else [])
    if st.shooting_tips and tips:
        extra.append(ft.Container(ft.Column([ft.Text("How to make it even better", color=TXT, size=13,
                                                     weight=ft.FontWeight.W_600),
                                             *[ft.Row([ft.Icon(ft.Icons.LIGHTBULB, color="#FFC440", size=16),
                                                       ft.Text(t, color=SUB, size=13, expand=True)], spacing=6,
                                                      vertical_alignment=ft.CrossAxisAlignment.START)
                                               for t in tips[:3]]], spacing=6),
                                  bgcolor="#222434", padding=10))
    return extra


def open_card_view(page, c, st, open_photo, on_back, back_label="‹ Back"):
    """The card on its own, close up: the whole photo in its real shape, the score and the bonus list, then what
    scored well. Tapping the photo opens it full screen."""
    W = page.width if isinstance(getattr(page, "width", None), (int, float)) and page.width else 400
    w = min(W, 520) - 24
    pic = card_picture(c, st, w, on_photo=lambda e: open_photo(c.output, getattr(c, "guides", None)))
    return ft.View(route="/card", bgcolor="#0B0C11", padding=12, controls=[
        ft.Row([ft.TextButton(back_label, on_click=lambda e: on_back())]),
        ft.Column([pic, *[ft.Container(x, width=w) for x in card_extras(c, st)]], scroll=ft.ScrollMode.AUTO,
                  expand=True, spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER)])


RING_SLOTS = 7          # the approved ring: a front card, two side cards, two off-screen, two backs at the top
TURN = 300              # ms for one turn: quick, so a swipe answers at once


def ring_image(c, st, width=540):
    """One card of the circle as a picture, drawn like the shared card, with the bold brushed-silver frame.
    Pictures keep their size on every phone, which widget scaling doesn't."""
    from goodeye import cardimage
    from goodeye import guides
    tier = c.tier if st.rarities else "Quartz"
    try:
        return cardimage.render_jpeg(guides.guided_copy(c.output, getattr(c, "guides", None)), tier, c.after, c.before, None, width,
                                     back=getattr(st, "card_back", None), parts=getattr(c, "parts", None),
                                     changes=list(getattr(c, "changes", None) or [])[:2], aspect=1.5)
    except Exception:                       # no photo to draw (it was deleted): a plain card back instead
        return "card_back.png"


def overlay(src, **kw):
    """A picture laid over the cards that never catches a tap meant for the card under it."""
    img = ft.Image(src=src, fit=ft.BoxFit.FILL, gapless_playback=True)
    return ft.Container(img, ignore_interactions=True, **kw)


def ring_images(cards, st):
    """Draws every card picture ahead of time (run in a thread while the photos polish)."""
    for c in cards:
        try:
            c.ring_img = ring_image(c, st)
        except Exception:
            c.ring_img = None
    for c in cards:                       # and the open card, so tapping a card opens it at once
        try:
            card_picture_file(c, st)
        except Exception:
            pass


class CardCircle:
    def __init__(self, page, cards, settings, tier_color, open_photo, on_summary, width=None, on_hold=None,
                 height=None):
        self.page, self.cards, self.st, self.tc = page, cards, settings, tier_color
        self.open_photo, self.on_summary, self.on_hold = open_photo, on_summary, on_hold
        self.n = len(cards)
        W = width or (page.width if isinstance(getattr(page, "width", None), (int, float)) and page.width else 400)
        W = min(W, 520)
        self.W = W
        # The geometry of the approved ring (anim-card-circle-6): a big front card, a tilted ring wider than the
        # screen so the side cards peek in from the edges with clear space between, and exactly two card backs
        # at the top, one each side, lined up. The whole ring is about 2 card-widths tall.
        self.cw = W * 0.66
        if isinstance(height, (int, float)) and height > 0:
            self.cw = max(150, min(self.cw, (height - 16) / 1.975))
        self.ch = self.cw * 1.5
        self.R = self.cw * 1.31
        self.lift = self.cw * 0.44
        self.slots = RING_SLOTS
        self.H = self.cw * 1.975 + 16
        self.cx = W / 2; self.cy = self.cw * 1.165 + 8
        self.pos = 0.0; self.spread = 1.0
        self._turned = False
        anim = lambda ms: ft.Animation(ms, ft.AnimationCurve.EASE_OUT_CUBIC)
        self.anim = anim
        # the tier-colour glow behind the front card
        self.glow = ft.Container(width=self.cw * 1.6, height=self.ch * 1.45, left=self.cx - self.cw * 0.8,
                                 top=self.cy - self.ch * 0.725, ignore_interactions=True,
                                 animate=ft.Animation(400, ft.AnimationCurve.EASE_IN_OUT))
        self.faces, self.boxes, self.dims, self.backs = [], [], [], []
        for i, c in enumerate(cards):
            img = getattr(c, "ring_img", None) or ring_image(c, settings)
            c.ring_img = img
            face = ft.Image(src=img, fit=ft.BoxFit.FILL, gapless_playback=True, left=0, top=0, right=0, bottom=0,
                            animate_opacity=ft.Animation(120, ft.AnimationCurve.LINEAR))
            back = ft.Image(src="card_back.png", fit=ft.BoxFit.FILL, gapless_playback=True, left=0, top=0, right=0,
                            bottom=0, opacity=0, animate_opacity=ft.Animation(120, ft.AnimationCurve.LINEAR))
            dim = ft.Container(bgcolor="#080812", opacity=0, left=0, top=0, right=0, bottom=0,
                               animate_opacity=anim(TURN))
            box = ft.Container(ft.Stack([face, back, dim]), key=f"card{i}", width=self.cw, height=self.ch,
                               data=c.tier,
                               left=self.cx - self.cw / 2, top=self.cy - self.ch / 2,
                               animate=anim(TURN), animate_position=anim(TURN), animate_opacity=anim(TURN),
                               on_click=lambda e, i=i: self.tap(i), on_long_press=lambda e, i=i: self.hold(i))
            self.faces.append(face); self.backs.append(back); self.dims.append(dim); self.boxes.append(box)
        # a batch under 7 fills the rest of the ring with card backs; they sit on the ring and turn with it
        self.M = max(self.n, self.slots)
        self.extra = []
        for k in range(self.M - self.n):
            dim = ft.Container(bgcolor="#080812", opacity=0.3, left=0, top=0, right=0, bottom=0)
            self.extra.append(ft.Container(
                ft.Stack([ft.Image(src="card_back.png", fit=ft.BoxFit.FILL, left=0, top=0, right=0, bottom=0), dim]),
                width=self.cw, height=self.ch, ignore_interactions=True,
                animate=anim(TURN), animate_position=anim(TURN), animate_opacity=anim(TURN)))
        # the light that runs round the front card's silver edge, the shine that sweeps it, and the sparkles
        fl, ft_ = self.cx - self.cw / 2, self.cy - self.ch / 2
        self.gleam = overlay("ring/gleam.webp", width=self.cw, height=self.ch, left=fl, top=ft_, opacity=0,
                             animate_opacity=ft.Animation(200, ft.AnimationCurve.EASE_OUT))
        self.sparkles = overlay("ring/sparks_0.webp", width=self.cw * 1.4, height=self.ch * 1.4,
                                left=self.cx - self.cw * 0.7, top=self.cy - self.ch * 0.7, opacity=0,
                                animate_opacity=ft.Animation(400, ft.AnimationCurve.EASE_OUT))
        self.dust = ft.Container(ft.Image(src="ring/dust.webp", fit=ft.BoxFit.COVER, gapless_playback=True),
                                 width=W, height=self.H, left=0, top=0, opacity=0, ignore_interactions=True,
                                 animate_opacity=ft.Animation(800, ft.AnimationCurve.EASE_OUT))   # behind the cards
        # while turning: a glowing track round the ring, and glitter streaming along it
        self.ty, self.tr = self.cy + self.cw * 0.44, self.cw * 0.47
        track = [cv.Oval(self.cx - self.R, self.ty - self.tr, self.R * 2, self.tr * 2,
                         paint=ft.Paint(color=c, stroke_width=w, style=ft.PaintingStyle.STROKE))
                 for c, w in (("#2E9682FF", 9), ("#5A9682FF", 4), ("#C8B4A0FF", 1.5))]
        self.track = cv.Canvas(track, width=W, height=self.H, left=0, top=0, opacity=0,
                               animate_opacity=ft.Animation(250, ft.AnimationCurve.EASE_OUT))
        self.trail = []
        for k in range(26):
            col = ["gold", "blue", "white", "violet"][k % 4]
            self.trail.append(overlay(f"ring/spark_{col}.png", width=10, height=10, left=self.cx, top=self.ty,
                                      opacity=0, animate_position=ft.Animation(TURN, ft.AnimationCurve.EASE_OUT),
                                      animate_opacity=ft.Animation(250, ft.AnimationCurve.EASE_OUT)))
        self.place_trail()
        self.stack = ft.Stack([], width=W, height=self.H, clip_behavior=ft.ClipBehavior.NONE)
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
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6, expand=True)
        self.layout()
        self._task = None

    # ---------- placing the cards on the ring ----------
    def place(self, d, box, hidden=False):
        """Puts a card d slots from the front, with the approved ring's maths. Returns its depth (1 = front)."""
        a = d * 2 * math.pi / self.slots
        z = math.cos(a)
        k = self.spread                                    # 0: piled in the middle, 1: the full ring
        x = self.cx + math.sin(a) * self.R * (1.0 if z > 0 else 1.0 + 0.12 * (-z)) * k   # back of the ring is narrower
        y = self.cy - (1 - z) * self.lift * k              # tilted ring: back higher, front lower
        sc = (0.38 + 0.62 * ((z + 1) / 2) ** 2) * (0.3 + 0.7 * k)   # nearer cards bigger, the front one full size
        squash = 1 - (1 - (0.5 + 0.5 * abs(z))) * k        # cards turned side-on look narrower
        w, h = self.cw * sc * squash, self.ch * sc
        box.width, box.height = w, h
        box.left, box.top = x - w / 2, y - h / 2
        box.opacity = 0 if hidden else 1
        return z

    def offset(self, k, pos=None):
        """How many slots ring member k (a card, or one of the backs that fill a small ring) sits from the front."""
        p = self.pos if pos is None else pos
        return (k - p + self.M // 2) % self.M - self.M // 2

    def layout(self, pos=None):
        order = []
        members = self.boxes + self.extra
        for k, box in enumerate(members):
            d = self.offset(k, pos)
            hidden = abs(d) > self.slots // 2 + 0.01          # a batch over 7: the rest wait out of sight
            dd = max(-3.5, min(3.5, d)) if hidden else d
            z = self.place(dd, box, hidden)
            if k < self.n:
                facing = z > -0.05
                self.faces[k].opacity = 1 if facing else 0
                self.backs[k].opacity = 0 if facing else 1
                self.dims[k].opacity = 0 if z > 0.97 else min(0.85 if facing else 0.3, 0.6 * max(0, 1 - z) ** 0.7)
            else:
                box.content.controls[1].opacity = min(0.3, 0.6 * max(0, 1 - z) ** 0.7)
            order.append((z, box))
        order.sort(key=lambda t: t[0])
        self.stack.controls = ([self.glow, self.track, self.dust] + self.trail + [b for _, b in order]
                               + [self.gleam, self.sparkles])          # the drifting specks never cross a card
        front = self.front()
        c = self.cards[front]
        col = self.tc.get(c.tier, "#7C5CFF") if self.st.rarities else "#7C5CFF"
        self.glow.gradient = ft.RadialGradient(colors=[ft.Colors.with_opacity(0.34, col),
                                                       ft.Colors.with_opacity(0.12, col), "#00000000"],
                                               stops=[0.0, 0.5, 1.0])
        if self.n <= 12:   # a batch is at most 10, so this is the normal case
            self.dots.controls = [ft.Container(width=22 if k == front else 10, height=5,
                                               bgcolor="#26C6FA" if k == front else "#3C4054") for k in range(self.n)]
        else:
            self.dots.controls = [ft.Text(f"{front + 1} of {self.n}", color=SUB, size=13)]

    def place_trail(self, pos=None):
        p = self.pos if pos is None else pos
        for k, im in enumerate(self.trail):           # glitter flows round the track in the turning direction
            q = k / len(self.trail) * 2 * math.pi - p * 2 * math.pi / self.slots * 1.6
            z2 = math.cos(q)
            px = self.cx + math.sin(q) * self.R * (1.0 if z2 > 0 else 1.0 + 0.12 * (-z2))
            py = self.ty + z2 * self.tr
            r = (3 + 5 * ((k * 7) % 5) / 4) * (0.5 + 0.5 * (z2 + 1) / 2) * 1.6 * self.cw / 320 * 2.2
            im.width = im.height = r * 2
            im.left, im.top = px - r, py - r
            im._z = z2

    def front(self):
        return round(self.pos) % self.M % self.n

    def hold(self, i):
        try:
            self.page.run_task(self.pop, i)        # the held card pops up, so it's clear which one the menu is for
        except Exception:
            pass
        if self.on_hold:
            self.on_hold(self.cards[i], i)

    async def pop(self, i):
        box = self.boxes[i]
        w, h, l, t = box.width, box.height, box.left, box.top
        box.animate = box.animate_position = ft.Animation(160, ft.AnimationCurve.EASE_OUT_BACK)
        box.width, box.height = w * 1.1, h * 1.1
        box.left, box.top = l - w * 0.05, t - h * 0.05 - h * 0.04
        try:
            self.page.update()
        except Exception:
            return
        await asyncio.sleep(0.22)
        box.animate = box.animate_position = ft.Animation(220, ft.AnimationCurve.EASE_IN_OUT)
        box.width, box.height, box.left, box.top = w, h, l, t
        try:
            self.page.update()
        except Exception:
            pass
        await asyncio.sleep(0.25)
        box.animate = box.animate_position = self.anim(TURN)

    def refresh_card(self, i):
        """Redraws one card, for example after it's saved."""
        try:
            self.cards[i].ring_img = ring_image(self.cards[i], self.st)
            self.faces[i].src = self.cards[i].ring_img
        except Exception:
            pass
        self.layout()
        try:
            self.page.update()
        except Exception:
            pass

    # ---------- moving ----------
    def slots_to(self, target, d):
        """How many ring slots to turn so card `target` comes to the front, going in direction d (+1 or -1)."""
        f = round(self.pos) % self.M
        return (target - f) % self.M if d > 0 else -((f - target) % self.M)

    def turn(self, d, target=None):
        """Turns the whole ring, card backs included, until the next card (or `target`) is in front."""
        if self.n < 2:
            return
        if target is None:
            target = (self.front() + (1 if d > 0 else -1)) % self.n
        steps = self.slots_to(target, d)
        start = round(self.pos)
        self.pos = start + steps
        self.place_trail()
        self.track.opacity = 1
        for im in self.trail:
            im.opacity = 1 if im._z > -0.3 else 0.45
        self.gleam.opacity = 0; self.sparkles.opacity = 0
        if abs(steps) > 1:
            try:                                       # a small batch spins past its card backs, one slot at a time
                self.page.run_task(self._spin, start, steps); return
            except Exception:
                pass
        self.layout()
        try:
            self.page.update()
        except Exception:
            return
        try:
            self.page.run_task(self._fade_trail)
        except Exception:
            pass

    async def _spin(self, start, steps):
        step = 1 if steps > 0 else -1
        ms = 110
        members = self.boxes + self.extra
        for b in members:
            b.animate = b.animate_position = ft.Animation(ms, ft.AnimationCurve.LINEAR)
        for j in range(1, abs(steps) + 1):
            self.layout(start + step * j)
            try:
                self.page.update()
            except Exception:
                return
            await asyncio.sleep(ms / 1000)
        for b in members:
            b.animate = b.animate_position = self.anim(TURN)
        await self._fade_trail()

    async def _fade_trail(self):
        await asyncio.sleep(TURN / 1000)
        for im in self.trail:
            im.opacity = 0
        self.track.opacity = 0
        self.settle()
        try:
            self.page.update()
        except Exception:
            pass

    def drag_start(self, e):
        self._dx = 0.0; self._turned = False

    def drag_move(self, e):
        d = getattr(e, "primary_delta", None)
        if d is None:
            ld = getattr(e, "local_delta", None)
            d = getattr(ld, "x", 0) if ld is not None else 0
        self._dx = getattr(self, "_dx", 0.0) + (d or 0)
        if not self._turned and abs(self._dx) > 28:      # turns as soon as the finger moves, not when it lifts
            self._turned = True
            self.turn(1 if self._dx < 0 else -1)

    def swipe(self, e):
        """A flick or a drag turns the circle one card (once per swipe)."""
        if getattr(self, "_turned", False):
            self._turned = False; self._dx = 0.0
            return
        v = getattr(e, "primary_velocity", None) or getattr(e, "velocity_x", None) or 0
        dx = getattr(self, "_dx", 0.0); self._dx = 0.0
        if v:
            self.turn(1 if v < 0 else -1)
        elif abs(dx) > 28:
            self.turn(1 if dx < 0 else -1)

    def tap(self, i):
        f = self.front()
        if i == f:
            self.open_card(i); return
        fwd, back = self.slots_to(i, 1), self.slots_to(i, -1)   # the shorter way round
        self.turn(1 if fwd <= -back else -1, target=i)

    # ---------- full screen card, then full screen photo ----------
    def open_card(self, i):
        c = self.cards[i]
        try:
            view = open_card_view(self.page, c, self.st, self.open_photo, self.close_card, "‹ Back to the circle")
        except Exception:                          # the photo is gone: nothing to open
            return
        self.page.views.append(view)
        self.page.update()


    def close_card(self):
        if len(self.page.views) > 1 or (self.page.views and self.page.views[-1].route == "/card"):
            self.page.views.pop(); self.page.update()

    # ---------- gleam, shine and sparkles, as in the animation ----------
    def settle(self):
        """The front card has landed: its edge gleams and sparkles twinkle round it. These are pictures that play by
        themselves, so nothing slows the next swipe."""
        self.sparkles.content.src = f"ring/sparks_{self.front() % 4}.webp"
        if os.environ.get("GOODEYE_STILL"):           # only for a test run of the screen check
            return
        self.gleam.opacity = 1; self.sparkles.opacity = 1; self.dust.opacity = 1

    async def fan_out(self):
        """The cards arrive piled in the middle and fan out into the ring while it turns in, as in the animation."""
        self.spread, self.pos = 0.0, -1.5
        for b in self.boxes + self.extra:
            b.animate = b.animate_position = None
        self.layout()
        try:
            self.page.update()
        except Exception:
            return
        await asyncio.sleep(0.12)
        self.spread, self.pos = 1.0, 0.0
        self.layout()
        for b in self.boxes + self.extra:
            b.animate = b.animate_position = ft.Animation(1200, ft.AnimationCurve.EASE_OUT_CUBIC)
        self.place_trail(); self.track.opacity = 1
        for im in self.trail:
            im.opacity = 1 if im._z > -0.3 else 0.45
        try:
            self.page.update()
        except Exception:
            return
        await asyncio.sleep(1.2)
        for b in self.boxes + self.extra:
            b.animate = b.animate_position = self.anim(TURN)
        await self._fade_trail()

    def start(self):
        try:
            self._task = self.page.run_task(self.fan_out)
        except Exception:
            self._task = None
