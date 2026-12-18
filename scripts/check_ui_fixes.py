"""Browser checks for OneTrip's address privacy, glide links and fading text (headless Chrome, nothing installed).

Usage (the app must be running): python scripts/check_ui_fixes.py [PORT] [mobile|desktop] [light|dark]
Prints one line per check. The exit code is 1 if any check fails.
"""
import json
import sys
import time

from headless import Page

port = sys.argv[1] if len(sys.argv) > 1 else "7860"
size = sys.argv[2] if len(sys.argv) > 2 else "mobile"
theme = sys.argv[3] if len(sys.argv) > 3 else "light"
WIDTH, HEIGHT = (390, 844) if size == "mobile" else (1440, 900)
failed = []

# Words on screen that a highlight is fading right now.
DIM = """(() => { const out = []; CSS.highlights.forEach((h) => h.forEach((r) => {
  const q = document.createRange(); q.setStart(r.startContainer, r.startOffset); q.setEnd(r.endContainer, r.endOffset);
  const b = q.getBoundingClientRect(); if (b.width && b.bottom > 0 && b.top < innerHeight) out.push(q.toString()); })); return out; })()"""

# What is typed in the address box -> the only thing the app may be sent.
ADDRESSES = {
    "Chesterfield, 12 Main St": "chesterfield", "08515, 12 Main Street": "08515", "Smith, 45 Elm Street": "",
    "12 Main St, Bldg 4": "", "12 Main St, Rear": "", "12 Main St, Chesterfield, NJ 08515": "08515",
    "12 Main St, Chesterfield Twp, NJ": "chesterfield township", "12 Main St, Old Bridge NJ 08857-1234": "08857",
    "12 Main St, Old Bridge, New Jersey": "old bridge", "12345 Main St": "", "08515 Main St": "", "12 Main St Apt 4": "",
}


def check(name, ok, detail=""):
    print("ok  " if ok else "FAIL", name, "" if ok else detail, flush=True)
    if not ok:
        failed.append(name)


def settled(where):
    time.sleep(1)
    dim = page.js(DIM)
    check(f"no faint words 1 s after the page stops: {where}", not dim, f"{len(dim)}: {' '.join(dim)[:160]}")


def press(char):
    page.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": char, "code": f"Key{char.upper()}", "text": char,
                                         "windowsVirtualKeyCode": ord(char.upper())})


page = Page(f"http://127.0.0.1:{port}/?__theme={theme}", WIDTH, HEIGHT, mobile=size == "mobile", theme=theme)
try:
    page.wait("window.ddPlace && CSS.highlights && document.querySelector('#suggest-btn') && document.querySelector('#town input')", "the page", 40)
    time.sleep(5)
    settled("opening screen")

    # The fade itself must still be there while the page moves, in both directions.
    for word, step in (("down", 14), ("up", -14)):
        seen = page.js(f"""new Promise((done) => {{ let n = 0, most = 0; const go = () => {{ scrollBy({{top: {step}, behavior: 'instant'}});
          most = Math.max(most, {DIM}.length); if (++n < 60) requestAnimationFrame(go); else done(most); }}; go(); }})""")
        check(f"words fade while scrolling {word}", seen > 3, seen)
    settled("after scrolling")

    # Address privacy: every request the page sends is recorded, then searched for street words.
    page.js("""window.sent = []; const real = window.fetch; window.fetch = (...x) => {
      sent.push(String(x[0] && x[0].url || x[0]) + ' ' + String(x[1] && x[1].body || '')); return real(...x); }; true""")
    for text, want in ADDRESSES.items():
        page.js(f"document.querySelector('#dd-address').value = {json.dumps(text)}")
        got = page.js("window.ddPlace()")
        check(f"address {text!r} gives the app {want!r}", got == want, repr(got))
        before = page.js("sent.length")
        page.click("document.getElementById('address-btn')")
        page.wait(f"sent.length > {before}", "the address request")
        time.sleep(.5)
    sent = " ".join(page.js("sent"))
    leaks = [w for w in ("Main", "Elm", "Smith", "Bldg", "Rear", "12345", "Apt 4") if w.lower() in sent.lower()]
    check("no street words in any request", sent and not leaks, leaks)
    page.js("document.querySelector('#dd-address').value = '08515, 12 Main Street'")
    page.click("document.getElementById('address-btn')")
    page.wait("document.querySelector('#town input').value.startsWith('Chesterfield')", "Chesterfield again")

    # Double-click a glide link, then type: the letter must stay and the page must not move.
    page.js("document.activeElement.blur(); scrollTo(0, 0)")
    time.sleep(.5)
    page.js("(() => { const a = document.querySelector('.mast-go a'); a.click(); a.click(); })()")
    time.sleep(2.5)
    check("the glide lands on step 1", page.js("document.activeElement.tagName === 'H2' && scrollY > 500"))
    page.js("(() => { const t = document.querySelector('#items textarea'); t.focus(); t.select(); })()")
    time.sleep(.5)
    top = page.js("scrollY")
    press("p")
    time.sleep(.5)
    check("typing after a double-click keeps the letter and the place",
          page.js("document.querySelector('#items textarea').value") == "p" and page.js("scrollY") == top
          and page.js("document.activeElement.tagName") == "TEXTAREA", page.js("[scrollY, document.activeElement.tagName]"))

    # The whole trip: nothing may stay faint at any step.
    page.type_into("#items textarea", "half a can of paint\nold towels\nplastic bags\na dead laptop")
    page.click("document.querySelector('#suggest-btn')")
    page.wait("document.querySelector('#review-line .review')", "the item rows")
    time.sleep(2)
    settled("item rows")
    page.click("[...document.querySelectorAll('#row-0 .detail-q label')].find((l) => l.innerText.trim() === 'Oil-based')")
    page.wait("document.querySelector('#review-line .review-ok')", "all items ready")
    page.click("document.querySelector('#plan-btn')")
    page.wait("document.querySelector('#plan .sign')", "the plan")
    time.sleep(1)
    settled("plan")
    page.js("scrollBy({top: 30, behavior: 'instant'}); dispatchEvent(new Event('beforeprint'))")
    time.sleep(.6)
    check("nothing fades while printing", not page.js(DIM))
    page.js("dispatchEvent(new Event('afterprint'))")
    sets = []
    for _ in range(3):  # there and back, so the same theme is compared each time
        for _ in range(2):
            page.js("document.body.classList.toggle('dark')")
            time.sleep(1.2)
        sets.append(page.js("CSS.highlights.size"))
    check("switching theme doesn't pile up highlight sets", len(set(sets)) == 1, sets)
    wrong = page.js("""new Promise((done) => { scrollBy({top: 14, behavior: 'instant'}); setTimeout(() => {
      const rules = [...document.styleSheets].flatMap((s) => { try { return [...s.cssRules]; } catch (e) { return []; } })
        .filter((r) => (r.selectorText || '').includes('highlight(ink'));
      const bad = []; let seen = 0;
      CSS.highlights.forEach((h, name) => { const rule = rules.find((r) => r.selectorText.includes(`(${name})`));
        h.forEach((g) => { seen++; const c = getComputedStyle(g.startContainer.parentElement).color;
          if (!rule || !rule.cssText.includes(c)) bad.push(`${g.startContainer.data.slice(g.startOffset, g.endOffset)} ${c}`); }); });
      done(seen ? bad : ['nothing was fading']); }, 120); })""")
    check("fading words keep their own colour after a theme switch", not wrong, wrong[:4])
    page.click("document.querySelector('#compare-btn')")
    page.wait("document.querySelectorAll('#compare-result .cmp-col').length === 2", "the comparison")
    time.sleep(2)
    settled("compare")
    if size == "mobile":
        check("both towns' names and stop counts fit on one screen",
              page.js("[...document.querySelectorAll('#compare-result .cmp-big')].every((e) => { const b = e.getBoundingClientRect(); "
                      "return b.top >= 0 && b.bottom <= innerHeight; })"))
finally:
    page.close()
sys.exit(1 if failed else 0)
