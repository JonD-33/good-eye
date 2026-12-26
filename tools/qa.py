"""Good Eye's QA run: opens the real app in Chrome, taps every screen, button and hold menu like a person, checks
each one did what it should, and times how long the app took to answer. Run it before every build goes out:

    python tools/screen_check.py &          # the app, in a browser tab
    python tools/qa.py OUT_DIR [phone|windows]

"phone" is a 412 by 870 phone screen, "windows" a 1280 by 800 Windows window. It writes OUT_DIR/qa.txt
(one line per check: PASS, SLOW or FAIL, with the time) and a screenshot of each step. Pictures are checked too:
an open card or a photo that came up blank or black fails, even when the buttons work.
The camera can't run in a browser; tests/test_app_flow.py covers its buttons."""
import io, os, sys, time
from selenium import webdriver

OUT = sys.argv[1] if len(sys.argv) > 1 else "qa"
MODE = sys.argv[2] if len(sys.argv) > 2 else "phone"
VW, VH = (412, 870) if MODE == "phone" else (1280, 800)
SLOW = 1.5          # seconds: a tap the app takes longer than this to answer is marked SLOW (this test computer is
                    # slower than a phone, so real phones answer faster)
os.makedirs(OUT, exist_ok=True)
opts = webdriver.ChromeOptions()
opts.add_argument("--headless=new"); opts.add_argument("--no-sandbox")
opts.add_argument(f"--window-size={VW},{VH + 45}")
d = webdriver.Chrome(options=opts)
d.execute_cdp_cmd("Emulation.setDeviceMetricsOverride", {"width": VW, "height": VH, "deviceScaleFactor": 2, "mobile": False})
lines = []
counts = {"PASS": 0, "SLOW": 0, "FAIL": 0}

FIND = """
const want = arguments[0];
const out = [];
for (const n of document.querySelectorAll('flt-semantics, flt-semantics *')) {
  const t = ((n.getAttribute && n.getAttribute('aria-label')) || '') + ' ' + (n.textContent || '');
  if (t.includes(want)) { const r = n.getBoundingClientRect(); if (r.width > 2 && r.height > 2)
      out.push([r.left, r.top, r.width, r.height]); }
}
return out;
"""


def find(text):
    if d.execute_script("return document.querySelectorAll('flt-semantics').length") == 0:
        d.execute_script("const p=document.querySelector('flt-semantics-placeholder'); if(p) p.click();")
        time.sleep(1)
    return d.execute_script(FIND, text) or []


def mouse(kind, x, y, buttons=0):
    d.execute_cdp_cmd("Input.dispatchMouseEvent", {"type": kind, "x": x, "y": y, "button": "left",
                                                   "buttons": buttons, "clickCount": 1})


def click_at(x, y, hold=0.0):
    mouse("mouseMoved", x, y); time.sleep(0.05)
    mouse("mousePressed", x, y, 1); time.sleep(0.08 + hold)
    mouse("mouseReleased", x, y)


def record(name, ok, secs=None, note=""):
    kind = "FAIL" if not ok else ("SLOW" if secs is not None and secs > SLOW else "PASS")
    counts[kind] += 1
    t = f" {secs:.2f} s" if secs is not None else ""
    lines.append(f"{kind} {name}{t}{(' - ' + note) if note else ''}")
    print(lines[-1], flush=True)
    return ok


def wait_for(text, secs=8.0, gone=False):
    t0 = time.time()
    while time.time() - t0 < secs:
        if bool(find(text)) != gone:
            return time.time() - t0
        time.sleep(0.15)
    return None


def box_for(text, biggest=False, below=None, max_frac=0.4):
    boxes = [b for b in find(text) if b[2] * b[3] < max_frac * VW * VH and (below is None or b[1] > below)]
    if not boxes:
        return None
    return max(boxes, key=lambda r: r[2] * r[3]) if biggest else min(boxes, key=lambda r: r[2] * r[3])


def tap(text, expect, name=None, secs=8.0, hold=0.0, biggest=False, gone=False, below=None):
    """Taps the button or label with this text, then waits for `expect` to show (or go, with gone)."""
    b = box_for(text, biggest, below)
    if not b:
        return record(name or f"tap {text}", False, note=f"no '{text}' on screen")
    click_at(b[0] + b[2] / 2, b[1] + b[3] / 2, hold)
    t = wait_for(expect, secs, gone)
    return record(name or f"tap {text}", t is not None, t, "" if t is not None else f"'{expect}' never showed")


def tap_at(x, y, expect, name, secs=8.0, hold=0.0, gone=False):
    click_at(x, y, hold)
    t = wait_for(expect, secs, gone)
    return record(name, t is not None, t, "" if t is not None else f"'{expect}' never showed")


def shot(name):
    path = os.path.join(OUT, f"{MODE}-{name}.png")
    d.save_screenshot(path)
    return path


def picture_ok(name, box, min_spread=18.0, min_colours=40):
    """The part of the screen in box shows a real picture: not one flat colour, not black, not grey."""
    from PIL import Image
    import numpy as np
    im = Image.open(io.BytesIO(d.get_screenshot_as_png())).convert("RGB")
    k = im.width / VW
    x, y, w, h = (int(v * k) for v in box)
    a = np.asarray(im.crop((x, y, x + w, y + h)), np.float32)
    spread = float(a.std())
    colours = len(np.unique((a[::4, ::4] // 16).reshape(-1, 3), axis=0))
    ok = spread >= min_spread and colours >= min_colours and a.mean() > 12
    return record(name, ok, note=f"picture spread {spread:.0f}, {colours} colours" + ("" if ok else ": looks blank"))


def front_card():
    """The front card of the circle, from the heading above it and the line below it (cards are pictures)."""
    top = find("You have a Good Eye"); below = find("Swipe to turn")
    if not top or not below:
        return None
    t = min(top, key=lambda r: r[2] * r[3]); b = min(below, key=lambda r: r[2] * r[3])
    st_top = t[1] + t[3] + 6; st_bot = b[1] - 17
    cw = (st_bot - st_top - 16) / 1.975; cy = st_top + cw * 1.165 + 8
    return [VW / 2 - cw / 2, cy - cw * 0.75, cw, cw * 1.5]


def swipe(dx):
    c = front_card() or [VW / 2 - 50, VH / 2 - 50, 100, 100]
    x, y = c[0] + c[2] / 2, c[1] + c[3] / 2
    before = d.get_screenshot_as_png()
    t0 = time.time()
    mouse("mouseMoved", x, y); mouse("mousePressed", x, y, 1)
    for i in range(1, 6):                       # a quick flick, so it isn't taken for a hold
        mouse("mouseMoved", x + dx * i / 5, y, 1); time.sleep(0.01)
    mouse("mouseReleased", x + dx, y)
    c = [0, c[1] + c[3] + 4, VW, 14]            # the dots under the circle say which card is in front
    while time.time() - t0 < 6:
        time.sleep(0.2)
        if changed(before, c):
            return time.time() - t0
    return None


def changed(png, box):
    from PIL import Image
    import numpy as np
    a = Image.open(io.BytesIO(png)).convert("L"); b = Image.open(io.BytesIO(d.get_screenshot_as_png())).convert("L")
    k = a.width / VW
    x, y, w, h = (int(v * k) for v in box)
    da = np.asarray(a.crop((x, y, x + w, y + h)), np.float32); db = np.asarray(b.crop((x, y, x + w, y + h)), np.float32)
    return float(np.abs(da - db).mean()) > 6


def back():
    for label in ("Back to the circle", "Back to card", "Back"):
        b = box_for("‹ " + label) or box_for(label)
        if b and b[1] < 80:
            click_at(b[0] + b[2] / 2, b[1] + b[3] / 2); time.sleep(0.8); return True
    return False


# ---------- the run ----------
t0 = time.time()
d.get("http://127.0.0.1:8550")
t = wait_for("Choose photos", 180)
record("app opens to the first screen", t is not None, None, f"{time.time() - t0:.1f} s to start")
shot("00-home")
if find("Collection"):                            # the collection before any card is saved: a nice empty look
    tap("Collection", "Your collection is waiting", "the empty collection shows its counters and a welcome")
    shot("00b-collection-empty")
    tap("Take a look", "Choose photos", "back to the first screen")
b = [x for x in find("Take a look") if x[1] < VH - 120 and 40 < x[3] < 200]
if b:
    b = min(b, key=lambda r: r[2] * r[3]); t1 = time.time(); click_at(b[0] + b[2] / 2, b[1] + b[3] / 2)
    t = wait_for("Polishing", 6)
    record("Take a look starts the loading ring", t is not None, t)
    t = wait_for("Your first", 120)
    record("photos polished and the first new-gem reveal shows", t is not None, None,
           f"{time.time() - t1:.1f} s for {len(os.listdir('tools/screen_photos')) if os.path.isdir('tools/screen_photos') else '?'} photos")
else:
    record("Take a look button", False, note="not found")

# the reveals: one for each gem got for the first time, the Masterpiece last, then any milestones
time.sleep(1.2); shot("01a-first-reveal")
seen = 0
while find("Next") and not find("Secret rating found") and seen < 6:
    seen += 1
    tap("Next", "Tap the photo to see it", f"reveal {seen}: Next goes to the next gem", secs=6)
    time.sleep(0.8)
record("each new gem gets its own reveal", seen >= 1, note=f"{seen + 1} reveals")
time.sleep(1.0); shot("01-masterpiece")
head = box_for("Secret rating found"); hint = box_for("Tap the photo to see it")
if head and hint:
    record("the Masterpiece reveal fits with no scrolling", bool(find("See your cards")) and
           box_for("See your cards")[1] + 40 < VH)
    card = [VW / 2 - 120, head[1] + head[3] + 30, 240, max(60, hint[1] - head[1] - head[3] - 50)]
    picture_ok("first Masterpiece card shows its picture", card)
    tap_at(VW / 2, card[1] + card[3] * 0.75, "Back", "tap the card: it opens close up")
    shot("02-masterpiece-card-open")
    picture_ok("the card opened close up isn't blank", [VW * 0.1, 60, VW * 0.8, min(VH - 120, VW * 1.3)])
    tap("Tap photo to open", "hold to share", "tap its photo: the photo opens full screen")
    shot("03-photo")
    picture_ok("the full-screen photo isn't black", [VW * 0.05, VH * 0.25, VW * 0.9, VH * 0.4])
    back(); back()
    wait_for("Secret rating found", 4)
    tap_at(VW / 2, card[1] + card[3] * 0.22, "hold to share", "tap the Masterpiece photo: it opens full screen")
    back()
else:
    record("first Masterpiece screen", False, note="its heading or hint is missing")
tap("See your cards", "Milestone reached", "the milestones reached come next", secs=8)
time.sleep(1.5); shot("03b-milestone")
for _ in range(8):                                 # each milestone: the burst, the medal, its name
    if find("Next") and find("Milestone reached"):
        tap("Next", "Milestone reached", "Next goes to the next milestone", secs=4)
    elif find("Nice!"):
        tap("Nice!", "Swipe to turn", "Nice! goes on to the circle", secs=10)
        break
    else:
        break

time.sleep(2.0); shot("04-circle")

# the card circle
c = front_card()
if c:
    picture_ok("front card in the circle shows its picture", c)
    t = swipe(-VW * 0.5); record("swipe left turns the circle", t is not None, t)
    if find("Delete this card"):                # the test browser took the flick for a hold: close the menu
        click_at(VW / 2, 40); time.sleep(0.8)
    time.sleep(1.2)
    t = swipe(VW * 0.5); record("swipe right turns it back", t is not None, t)
    time.sleep(1.2); shot("05-after-swipes")
    c = front_card()
    tap_at(c[0] + c[2] / 2, c[1] + c[3] / 2, "Back to the circle", "tap the front card: it opens")
    time.sleep(1.0); shot("06-card-open")
    picture_ok("the open card shows the photo and score, not a blank box", [VW * 0.1, 60, VW * 0.8, min(VH - 120, VW * 1.3)])
    tap("Tap photo to open", "hold to share", "tap the open card's photo: full screen")
    time.sleep(0.6); shot("07-full-screen")
    picture_ok("the full-screen photo isn't black", [VW * 0.05, VH * 0.25, VW * 0.9, VH * 0.4])
    if find("hide the guide"):
        tap_at(VW / 2, VH / 2, "show the guide", "tap the photo: the guide hides")
        tap_at(VW / 2, VH / 2, "hide the guide", "tap again: the guide comes back")
    else:
        lines.append("NOTE this card earned no guide, so the guide taps were skipped")
    tap_at(VW / 2, VH / 2, "Share the photo", "hold the photo: share and save menu", hold=0.9)
    shot("08-photo-hold-menu")
    record("the photo menu offers Save to my phone", bool(find("Save to my phone")))
    d.execute_cdp_cmd("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
    d.execute_cdp_cmd("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
    time.sleep(0.8)
    if find("Share the photo"):
        click_at(VW / 2, 40); time.sleep(0.8)
    back(); time.sleep(0.6); back()
    t = wait_for("Swipe to turn", 4); record("back buttons return to the circle", t is not None, t)
    c = front_card()
    tap_at(c[0] + c[2] / 2, c[1] + c[3] / 2, "Save to my collection", "hold the front card: its menu", hold=1.4)
    shot("09-card-hold-menu")
    record("the card menu offers Share, Save to my phone and Delete",
           bool(find("Share")) and bool(find("Save to my phone")) and bool(find("Delete this card")))
    tap("Save to my collection", "Save to my collection", "Save to my collection", gone=True)
    time.sleep(0.6)
    tap_at(c[0] + c[2] / 2, c[1] + c[3] / 2, "Saved in your collection", "the saved card says so when held", hold=1.4)
    d.execute_cdp_cmd("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
    time.sleep(0.8)
    if find("Saved in your collection"):
        click_at(VW / 2, 40); time.sleep(0.8)
else:
    record("card circle", False, note="the circle didn't show")

# leaving the circle, the collection and the settings
tap("See the summary", "Delete these", "See the summary asks about the cards not saved")
tap("No, go back", "Swipe to turn", "No, go back stays on the circle")
tap("Collection", "Delete these", "the Collection tab asks first")
tap("Yes, delete", "My collection", "Yes, delete opens the collection")
shot("10-collection")
record("the saved card is in the collection", bool(find("1 card")) or bool(find("Quartz")))
tap("Settings", "Card back", "the Settings tab opens")
shot("11-settings")
for name in ("Red", "Indigo"):
    b = box_for(name)
    record(f"Settings: card back {name} can be picked", b is not None)
    if b:
        click_at(b[0] + b[2] / 2, b[1] + b[3] / 2); time.sleep(0.5)
if find("Learn"):
    tap("Learn", "Rule of thirds", "the Learn tab opens")
    shot("12-learn")
    tap("Rule of thirds", "nine equal boxes", "Learn: the Rule of thirds tab opens")
    shot("13-learn-thirds")
    b = box_for("Example picture made by Good Eye")
    if b:                                         # the picture sits just above its caption
        tap_at(VW / 2, b[1] - 60, "show the guide", "Learn: tapping the picture hides the guide")
tap("Take a look", "Choose photos", "the Take a look tab goes home")
if find("Take a photo"):                        # the camera screen's layout (a browser has no camera to show)
    tap("Take a photo", "0 taken", "the camera screen opens with its buttons")
    shot("14-camera")
    record("the camera screen shows Sport mode and Done", bool(find("Sport")) and bool(find("Done")))
    tap("Done", "Choose photos", "Done leaves the camera")
lines.append("NOTE the camera can't run in a browser: tests/test_app_flow.py presses its shutter, sound, switch and Done")

with open(os.path.join(OUT, f"qa-{MODE}.txt"), "w") as f:
    f.write(f"Good Eye QA, {MODE} ({VW} by {VH}): {counts['PASS']} passed, {counts['SLOW']} slow, "
            f"{counts['FAIL']} failed\n" + "\n".join(lines) + "\n")
print(f"{counts['PASS']} passed, {counts['SLOW']} slow, {counts['FAIL']} failed")
d.quit()
