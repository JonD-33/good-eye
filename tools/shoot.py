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
opts.add_experimental_option("mobileEmulation", {"deviceMetrics": {"width": 412, "height": 915, "pixelRatio": 2.625},
                                                 "userAgent": "Mozilla/5.0 (Linux; Android 14) Mobile"})
d = webdriver.Chrome(options=opts)
results = []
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


def semantics_on():
    d.execute_script("const p=document.querySelector('flt-semantics-placeholder'); if(p) p.click();")
    time.sleep(1)


def find(text):
    semantics_on()
    return d.execute_script(FIND, text) or []


def click_at(x, y):
    ActionChains(d).move_by_offset(0, 0).perform()
    d.execute_script("""
      const el = document.elementFromPoint(arguments[0], arguments[1]);
      for (const t of ['pointerdown','pointerup']) el.dispatchEvent(new PointerEvent(t, {clientX:arguments[0],
        clientY:arguments[1], bubbles:true, pointerType:'touch', isPrimary:true, pointerId:1, buttons: t=='pointerdown'?1:0}));
    """, x, y)
    time.sleep(1.5)


def tap(text, pick="first"):
    boxes = find(text)
    if not boxes:
        results.append(f"could not find: {text}")
        return False
    b = max(boxes, key=lambda r: r[2] * r[3]) if pick == "largest" else boxes[0]
    click_at(b[0] + b[2] / 2, b[1] + b[3] / 2)
    return True


def shot(name, expect=None):
    time.sleep(1.5)
    path = os.path.join(OUT, name + ".png")
    d.save_screenshot(path)
    try:                                   # a small copy in the log too, so the check can be read without artifacts
        import base64, io
        from PIL import Image
        im = Image.open(path).convert("RGB"); im.thumbnail((540, 1200))
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=70)
        print(f"@@SHOT {name} " + base64.b64encode(buf.getvalue()).decode() + " @@END", flush=True)
    except Exception as ex:
        print("shot copy failed", ex)
    if expect:
        ok = bool(find(expect))
        results.append(f"{name}: {'OK' if ok else 'MISSING'} '{expect}'")


def swipe(dx):
    boxes = find("SCORE")
    b = max(boxes, key=lambda r: r[2] * r[3]) if boxes else [150, 400, 100, 100]
    x, y = int(b[0] + b[2] / 2), int(b[1] + b[3] / 2)
    d.execute_script("""
      const [x,y,dx] = arguments; const el = document.elementFromPoint(x,y);
      const ev = (t, cx) => el.dispatchEvent(new PointerEvent(t, {clientX:cx, clientY:y, bubbles:true,
          pointerType:'touch', isPrimary:true, pointerId:2, buttons: t=='pointerup'?0:1}));
      ev('pointerdown', x); for (let i=1;i<=10;i++) ev('pointermove', x+dx*i/10); ev('pointerup', x+dx);
    """, x, y, dx)
    time.sleep(2)


d.get("http://127.0.0.1:8550")
for _ in range(90):                                     # wait for the cards
    time.sleep(2)
    if find("Swipe to turn"):
        break
print("semantics nodes:", d.execute_script("return document.querySelectorAll('flt-semantics').length"))
print("page:", d.execute_script("return document.body.innerHTML.slice(0, 600)"))
shot("01-circle", "You have a Good Eye")
tap("SCORE", "largest"); shot("02-open-card", "Back to the circle")
tap("Tap photo to open"); shot("03-photo-alone", "Back to card")
tap("Back to card"); tap("Back to the circle"); shot("04-back-to-circle", "Swipe to turn")
swipe(-220); shot("05-after-swipe", "Swipe to turn")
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
