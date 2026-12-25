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


def click_at(x, y):
    ActionChains(d).move_by_offset(0, 0).perform()
    d.execute_script("""
      const el = document.elementFromPoint(arguments[0], arguments[1]);
      const sem = el.closest && el.closest('flt-semantics');
      if (sem && (sem.getAttribute('role') === 'button' || sem.querySelector('[role=button]') || el.closest('[role=button]'))) {
        (el.closest('[role=button]') || sem).click();          // buttons answer a click on their accessibility node
        return;
      }
      for (const t of ['pointerdown','pointerup']) el.dispatchEvent(new PointerEvent(t, {clientX:arguments[0],
        clientY:arguments[1], bubbles:true, pointerType:'mouse', isPrimary:true, pointerId:1, buttons: t=='pointerdown'?1:0}));
    """, x, y)
    time.sleep(1.5)


def tap(text, pick="first", exact=False):
    boxes = find(text, exact)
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
          pointerType:'mouse', isPrimary:true, pointerId:2, buttons: t=='pointerup'?0:1}));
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
tap("Tap photo to open"); shot("03-photo-alone", "Back")
tap("\u2039 Back", exact=True); tap("Back to the circle"); shot("04-back-to-circle", "Swipe to turn")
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
