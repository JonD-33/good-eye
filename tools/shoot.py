"""Drives the app in Chrome at phone size, taps through the card circle like a person would, and saves a
screenshot after each step plus a results list (see .github/workflows/screens.yml)."""
import json, os, sys, time
from selenium import webdriver
from selenium.webdriver.common.action_chains import ActionChains

OUT = sys.argv[1] if len(sys.argv) > 1 else "screens"
os.makedirs(OUT, exist_ok=True)
opts = webdriver.ChromeOptions()
opts.add_argument("--headless=new")
opts.add_argument("--no-sandbox")
opts.add_argument("--window-size=412,915")              # phone size; desktop mode so accessibility can be switched on
opts.add_argument("--force-device-scale-factor=2.625")
d = webdriver.Chrome(options=opts)
# a phone-sized page (412 by 870, like a Pixel with the status bar taken off)
d.execute_cdp_cmd("Emulation.setDeviceMetricsOverride", {"width": 412, "height": 870, "deviceScaleFactor": 2.625, "mobile": False})
results = []
FIND = """
const want = arguments[0], exact = arguments[1];
const out = [];
for (const n of document.querySelectorAll('flt-semantics, flt-semantics *')) {
  const t = ((n.getAttribute && n.getAttribute('aria-label')) || '') + ' ' + (n.textContent || '');
  if (exact ? t.trim() === want || t.trim() === want + ' ' + want : t.includes(want)) { const r = n.getBoundingClientRect(); if (r.width > 2 && r.height > 2)
      out.push([r.left, r.top, r.width, r.height]); }
}
return out;
"""


def semantics_on():
    """Switches on Flutter's accessibility tree, which names every button and text, so the check can find them."""
    if d.execute_script("return document.querySelectorAll('flt-semantics').length") > 0:
        return
    d.execute_script("const p=document.querySelector('flt-semantics-placeholder'); if(p) p.click();")
    time.sleep(1)


def find(text, exact=False):
    semantics_on()
    return d.execute_script(FIND, text, exact) or []


def mouse(kind, x, y, buttons=0):
    d.execute_cdp_cmd("Input.dispatchMouseEvent", {"type": kind, "x": x, "y": y, "button": "left",
                                                   "buttons": buttons, "clickCount": 1})


def click_at(x, y):
    """A real mouse click through Chrome's own input, like a person's."""
    mouse("mouseMoved", x, y); time.sleep(0.1)
    mouse("mousePressed", x, y, 1); time.sleep(0.08)
    mouse("mouseReleased", x, y)
    time.sleep(1.5)


def front_card_box():
    """The front card of the circle, worked out from the heading above it and the line of text below it
    (the cards are pictures, so they carry no text to find)."""
    top = find("You have a Good Eye"); below = find("Swipe to turn")
    if not top or not below:
        return []
    t = min(top, key=lambda r: r[2] * r[3]); b = min(below, key=lambda r: r[2] * r[3])
    st_top = t[1] + t[3] + 6; st_bot = b[1] - 6 - 5 - 6
    cw = (st_bot - st_top - 16) / 1.975; cy = st_top + cw * 1.165 + 8
    return [[412 / 2 - cw / 2, cy - cw * 0.75, cw, cw * 1.5]]


def tap(text, pick="first", exact=False):
    boxes = front_card_box() if text == "SCORE" else find(text, exact)   # the ring's cards are pictures
    if not boxes:
        results.append(f"could not find: {text}")
        return False
    # the smallest box holding the text is the button or label itself (bigger ones are whole screens);
    # for the front card, the biggest SCORE that isn't a whole screen
    small = [r for r in boxes if r[2] * r[3] < 0.4 * 412 * 870] or boxes
    b = max(small, key=lambda r: r[2] * r[3]) if pick == "largest" else min(boxes, key=lambda r: r[2] * r[3])
    results.append(f"tap {text!r} at {[round(v) for v in b]} of {len(boxes)}")
    click_at(b[0] + b[2] / 2, b[1] + b[3] / 2)
    return True


def shot(name, expect=None):
    time.sleep(1.5)
    path = os.path.join(OUT, name + ".png")
    d.save_screenshot(path)
    if expect:
        ok = bool(find(expect))
        results.append(f"{name}: {'OK' if ok else 'MISSING'} '{expect}'")


def swipe(dx, mid=None):
    boxes = front_card_box()
    small = [r for r in boxes if r[2] * r[3] < 0.4 * 412 * 870]
    b = max(small, key=lambda r: r[2] * r[3]) if small else [150, 300, 100, 100]
    x, y = b[0] + b[2] / 2, b[1] + b[3] / 2
    mouse("mouseMoved", x, y); mouse("mousePressed", x, y, 1)
    for i in range(1, 11):
        mouse("mouseMoved", x + dx * i / 10, y, 1); time.sleep(0.02)
    mouse("mouseReleased", x + dx, y)
    if mid:                                     # catch the ring while it turns, with the track and glitter
        time.sleep(0.1); d.save_screenshot(os.path.join(OUT, mid + ".png"))
    time.sleep(2)


d.get("http://127.0.0.1:8550")
def wait_for(text, secs=30):
    for _ in range(int(secs / 2)):
        if find(text):
            return True
        time.sleep(2)
    return False


wait_for("Choose photos")
shot("00-home", "Choose photos")
boxes = [b for b in find("Take a look") if b[1] < 870 - 120 and b[3] > 40 and b[3] < 200]   # the big button, not the tab
results.append(f"take a look boxes: {[[round(v) for v in b] for b in boxes]}")
if boxes:
    b = min(boxes, key=lambda r: r[2] * r[3]); click_at(b[0] + b[2] / 2, b[1] + b[3] / 2)
wait_for("Your first", 120)                     # the first card of each new gem, one at a time
time.sleep(1.2); d.save_screenshot(os.path.join(OUT, "00a-first-reveal.png"))
for _ in range(6):
    if find("Secret rating found"):
        break
    tap("Next"); time.sleep(1.5)
if wait_for("Secret rating found", 10):
    time.sleep(1.2); d.save_screenshot(os.path.join(OUT, "00b-masterpiece.png"))
    results.append("00b-masterpiece: OK 'Secret rating found'")
    tap("See your cards")
else:
    results.append("00b-masterpiece: MISSING 'Secret rating found'")
if wait_for("Milestone reached", 10):           # the milestones reached, each with the burst and its medal
    time.sleep(1.5); d.save_screenshot(os.path.join(OUT, "00m-milestone.png"))
    for _ in range(10):
        if find("Nice!"):
            tap("Nice!"); break
        tap("Next"); time.sleep(1.2)
time.sleep(0.45); d.save_screenshot(os.path.join(OUT, "00c-fanning-out.png"))
wait_for("Swipe to turn", 30)
print("semantics nodes:", d.execute_script("return document.querySelectorAll('flt-semantics').length"))
print("page:", d.execute_script("return document.body.innerHTML.slice(0, 600)"))
shot("01-circle", "You have a Good Eye")
if os.environ.get("SHOOT_LOOK"):                       # the look run: the circle, a turn, and the card after it
    swipe(-220, "05a-turning"); shot("05-after-swipe")
    with open(os.path.join(OUT, "results.txt"), "w") as f:
        f.write("\n".join(results) + "\n")
    d.quit(); raise SystemExit
tap("SCORE", "largest"); shot("02-open-card", "Back to the circle")
tap("Tap photo to open"); shot("03-photo-alone", "Back to card")
tap("Back to card"); tap("Back to the circle"); shot("04-back-to-circle", "Swipe to turn")
swipe(-220, "05a-turning"); shot("05-after-swipe", "Swipe to turn")
tap("SCORE", "largest"); shot("06-open-after-swipe", "Back to the circle")
tap("Back to the circle")
tap("See the summary"); shot("07-summary-asks", "Delete these")
tap("No, go back"); shot("08-stayed", "Swipe to turn")
tap("Collection"); shot("09-tab-asks", "Delete these")
tap("Yes, delete"); shot("10-collection", "My collection")
tap("Settings"); shot("11-settings", "Card back")
with open(os.path.join(OUT, "results.txt"), "w") as f:
    f.write("\n".join(results) + "\n")
print("\n".join(results))
d.quit()
