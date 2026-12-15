"""Run OneTrip's whole journey in headless Chrome and check that the page really responds.

Usage (the app must be running on port 7860):
    python scripts/check_ui_flow.py OUT_DIR mobile|desktop light|dark [--reduced]

It drives Chrome over --remote-debugging-pipe with the standard library only, saves full-page
screenshots into OUT_DIR, and prints a JSON report. The exit code is 1 if any check fails.

Checked: the empty-items message, item suggestions, the review line, "Answer it" links moving
focus, one-tap answers, removing and adding rows, the visit day, the trip sign, the two-town
comparison, switching town, a directory-only town, screen-reader announcements, keyboard focus
after a removal, no sideways scrolling, and (with --reduced) that motion is off.
"""
import base64
import json
import os
import subprocess
import sys
import tempfile
import time

def _visit_saturday():
    """The next Saturday (from tomorrow) when both Chesterfield stops have no published closure."""
    import datetime
    rules = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "rules.json")))
    closed = set(c for f in rules["facilities"].values() for c in f.get("closures", []))
    day = datetime.date.today() + datetime.timedelta(days=1)
    while day.weekday() != 5 or day.isoformat() in closed:
        day += datetime.timedelta(days=1)
    return day


VISIT = _visit_saturday()
DAY_SHORT = f"{VISIT:%b} {VISIT.day}"            # what's typed into the day box, e.g. "Dec 19"
DAY_LONG = f"Sat, {DAY_SHORT}"                    # what the plan shows

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
out_dir, size, theme = sys.argv[1], sys.argv[2], sys.argv[3]
reduced = "--reduced" in sys.argv
WIDTH, HEIGHT, MOBILE = (375, 812, True) if size == "mobile" else (1180, 900, False)
tag = f"{size}-{theme}{'-reduced' if reduced else ''}"
os.makedirs(out_dir, exist_ok=True)

r_in, w_in = os.pipe()    # chrome reads commands from fd 3
r_out, w_out = os.pipe()  # chrome writes replies to fd 4
profile = tempfile.mkdtemp(prefix="cdp-")
args = [CHROME, "--headless=new", "--remote-debugging-pipe", "--no-first-run", "--disable-gpu",
        f"--user-data-dir={profile}", "about:blank"]


def child():
    os.dup2(r_in, 3)
    os.dup2(w_out, 4)


proc = subprocess.Popen(args, pass_fds=(3, 4), preexec_fn=child, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.close(r_in)
os.close(w_out)
wfile, rfile = os.fdopen(w_in, "wb"), os.fdopen(r_out, "rb")
buf, msg_id = b"", 0


def send(method, params=None, session=None):
    global buf, msg_id
    msg_id += 1
    msg = {"id": msg_id, "method": method, "params": params or {}}
    if session:
        msg["sessionId"] = session
    wfile.write(json.dumps(msg).encode() + b"\0")
    wfile.flush()
    while True:
        while b"\0" not in buf:
            chunk = os.read(rfile.fileno(), 1 << 16)
            if not chunk:
                raise RuntimeError("chrome closed")
            buf += chunk
        raw, buf = buf.split(b"\0", 1)
        reply = json.loads(raw)
        if reply.get("id") == msg_id:
            if "error" in reply:
                raise RuntimeError(f"{method}: {reply['error']}")
            return reply["result"]


target = send("Target.createTarget", {"url": "about:blank"})["targetId"]
s = send("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
send("Emulation.setDeviceMetricsOverride", {"width": WIDTH, "height": HEIGHT, "deviceScaleFactor": 2, "mobile": MOBILE}, s)
send("Emulation.setEmulatedMedia", {"features": [
    {"name": "prefers-color-scheme", "value": theme},
    {"name": "prefers-reduced-motion", "value": "reduce" if reduced else "no-preference"}]}, s)
send("Page.enable", {}, s)
send("Page.navigate", {"url": f"http://127.0.0.1:7860/?__theme={theme}"}, s)


def js(expr):
    r = send("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True}, s)
    if "exceptionDetails" in r:
        raise RuntimeError(json.dumps(r["exceptionDetails"])[:800])
    return r["result"].get("value")


def wait(expr, what, seconds=10):
    end = time.time() + seconds
    while time.time() < end:
        if js(f"!!({expr})"):
            return True
        time.sleep(0.15)
    raise RuntimeError(f"timed out waiting for: {what}")


def shot(name):
    time.sleep(0.5)  # let 160 ms effects finish
    height = js("Math.ceil(document.documentElement.scrollHeight)")
    data = send("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True,
                                           "clip": {"x": 0, "y": 0, "width": WIDTH, "height": height, "scale": 1}}, s)["data"]
    with open(os.path.join(out_dir, f"{tag}-{name}.png"), "wb") as f:
        f.write(base64.b64decode(data))


def key(k, code, vk):
    """Press a key. Enter carries its character, so fields that listen for "keypress" submit."""
    down = {"type": "keyDown", "key": k, "code": code, "windowsVirtualKeyCode": vk}
    if k == "Enter":
        down["text"] = "\r"
    send("Input.dispatchKeyEvent", down, s)
    send("Input.dispatchKeyEvent", {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk}, s)


def type_into(selector, text):
    """Focus a field, replace its text, the way a person typing would."""
    js(f"(() => {{ const e = document.querySelector({json.dumps(selector)}); e.focus(); e.select && e.select(); }})()")
    send("Input.insertText", {"text": text}, s)


def click(expr):
    js(f"({expr}).click()")


def text_of(selector):
    return js(f"(document.querySelector({json.dumps(selector)}) || {{innerText: ''}}).innerText")


# Gradio renders each row as two nested divs with the same id and class; count the outer one.
VISIBLE_ROWS = "[...document.querySelectorAll(':not(.item-row) > .item-row[id]')].filter(r => r.offsetParent !== null)"
report, failed = {}, []


def check(name, ok, detail=""):
    report[name] = {"ok": bool(ok), "detail": detail}
    if not ok:
        failed.append(name)


def no_sideways(name):
    check(f"no sideways scroll: {name}", js("document.documentElement.scrollWidth <= window.innerWidth + 1"),
          js("document.documentElement.scrollWidth + ' vs ' + window.innerWidth"))


try:
    wait("document.querySelector('#suggest-btn') && document.querySelector('#town input')", "the page")
    time.sleep(1.8)  # the page stays quiet for 1.5 s before it starts announcing changes
    shot("1-start")
    no_sideways("start")
    check("masthead names the covered towns",
          "Burlington County towns" in text_of(".mast-cov") and "Old Bridge Township" in text_of(".mast-cov"),
          text_of(".mast-cov")[:120])
    check("town shows a coverage chip", "Ready to plan" in text_of("#town-note"), text_of("#town-note")[:80])
    check("photo readiness is stated", js("document.querySelector('#photo-path') !== null"))

    # Nothing typed: a message beside the box, not a silent no-op.
    click("document.querySelector('#suggest-btn')")
    wait("document.querySelector('#items-error .field-error')", "the empty-items message")
    check("empty items: message by the box", "Type at least one item" in text_of("#items-error"))

    # Four lines: one sure, one ambiguous, one needing a detail, one not covered.
    type_into("#items textarea", "a dead Chromebook\nbags\nhalf a can of paint\nan old mattress")
    click("document.querySelector('#suggest-btn')")
    wait(f"{VISIBLE_ROWS}.length === 4", "four item rows")
    wait("document.querySelector('#review-line .review')", "the review line")
    check("empty-items message cleared", text_of("#items-error").strip() == "")
    time.sleep(0.6)
    check("focus moves to the review step when it appears",
          js("!!document.activeElement.closest('#review') && document.activeElement.tagName === 'H2'"),
          js("document.activeElement.tagName"))
    check("review line counts what's missing", "2 items still need an answer" in text_of("#review-line"), text_of("#review-line"))
    check("ambiguous row offers one-tap choices",
          js("[...document.querySelectorAll('#row-1 .quick-pick label')].map(l => l.innerText.trim()).join('|')")
          .startswith("Plastic bags|Cardboard or paper"))
    shot("2-review")
    no_sideways("review")

    # Plan too early: OneTrip asks, and the link takes the keyboard to the row.
    busy = js("(() => { const b = document.querySelector('#plan-btn'); b.click(); "
              "return b.getAttribute('aria-busy') + '/' + b.classList.contains('dd-busy'); })()")
    check("primary button shows a working state at once", busy == "true/true", busy)
    wait("document.querySelector('#plan .needs-more')", "the 'Almost there' prompt")
    wait("document.querySelector('#plan-btn').getAttribute('aria-busy') === 'false'", "the working state to clear")
    check("unanswered items are listed with links", js("document.querySelectorAll('#plan .needs-more a.dd-jump').length") == 2)
    click("document.querySelector('#plan .needs-more a.dd-jump')")
    time.sleep(0.4)
    check("'Answer it' moves focus into the row", js("!!document.activeElement.closest('#row-1')"),
          js("document.activeElement.tagName + ' in ' + (document.activeElement.closest('.item-row[id]') || {id: 'none'}).id"))
    shot("3-almost-there")

    # Answer both. The prompt was showing, so the plan appears without pressing the button again.
    click("[...document.querySelectorAll('#row-1 .quick-pick label')].find(l => l.innerText.trim() === 'Plastic bags')")
    wait("document.querySelector('#row-1 .status-ok')", "row 1 ready")
    click("[...document.querySelectorAll('#row-2 .detail-q label')].find(l => l.innerText.trim() === 'Oil-based')")
    wait("document.querySelector('#row-2 .status-ok')", "row 2 ready")
    wait("document.querySelector('#plan .sign')", "the trip after the last answer")
    wait("document.querySelector('#review-line .review-ok')", "the all-ready review line")
    check("review line says all ready", "All 4 items are ready" in text_of("#review-line"), text_of("#review-line"))
    check("selected one-tap choice is marked", js("document.querySelector('#row-1 .quick-pick input:checked') !== null"))
    check("trip sign shows town and day context",
          "Chesterfield Township" in text_of("#plan .trip-where") and "Any day" in text_of("#plan .trip-day"))
    check("not-covered item sits apart with a fix link",
          js("document.querySelectorAll('#plan .check-first a.dd-jump').length") == 1, text_of("#plan .check-first")[:120])
    check("coverage reads 3 of 4", "3 of 4 items sorted" in text_of("#plan .coverage"), text_of("#plan .coverage"))
    check("trip update is announced", "Trip plan for Chesterfield Township" in text_of("#dd-live"), text_of("#dd-live"))

    # Remove the mattress: the row goes, focus stays on the page, the plan follows.
    js("document.querySelector('#row-3 button.row-remove').focus()")
    click("document.querySelector('#row-3 button.row-remove')")
    wait(f"{VISIBLE_ROWS}.length === 3", "three rows after removing one")
    wait("document.querySelector('#plan .coverage').innerText.includes('3 of 3')", "the plan without the removed item")
    time.sleep(0.6)
    check("focus stays on the page after a removal", js("document.activeElement !== document.body"),
          js("document.activeElement.tagName"))
    check("no 'needs checking' block once the item is gone", js("document.querySelector('#plan .check-first') === null"))

    # Add one more by typing it in the review step.
    type_into("#add-box textarea, #add-box input", "old towels")
    key("Enter", "Enter", 13)
    wait(f"{VISIBLE_ROWS}.length === 4", "the added row")
    wait("document.querySelector('#plan .coverage').innerText.includes('4 of 4')", "the plan with the added item")
    check("added row was suggested", "Clothes, linens" in js(f"{VISIBLE_ROWS}.map(r => r.innerText).join(' ')"))
    check("add box is cleared", js("document.querySelector('#add-box textarea, #add-box input').value") == "")

    # Pick the visit day: the next Saturday when both Chesterfield stops are open (date-proof, so the check
    # keeps working after Dec 12, the last Old Bridge paint day on file).
    # Focus alone (no select-all by this script): the page selects the old text, so typing replaces it.
    js("document.querySelector('#day input').focus()")
    time.sleep(0.3)
    send("Input.insertText", {"text": DAY_SHORT}, s)
    time.sleep(0.4)
    check("typing in a list box searches it", js("document.querySelector('#day input').value") == DAY_SHORT,
          js("document.querySelector('#day input').value"))
    key("Enter", "Enter", 13)
    wait(f"document.querySelector('#plan .trip-day').innerText.includes('{DAY_LONG}')", f"the plan for {DAY_SHORT}")
    check("day shows on the sign", DAY_LONG in text_of("#plan .sign h2"), text_of("#plan .sign h2"))
    check("each stop has tickable items", js("document.querySelectorAll('#plan .stop .tick input[type=checkbox]').length") == 4)
    click("document.querySelector('#plan .stop .tick input')")
    check("an item can be ticked off", js("document.querySelector('#plan .stop .tick input').checked === true"))
    check("what to know shows, details and sources are folded",
          js("document.querySelector('#plan .stop .before li').checkVisibility() && "
             "!document.querySelector('#plan .stop details[open]') && [...document.querySelectorAll('#plan .stop details.fold')].some(d => !d.open && d.innerText.includes('Official sources'))"))
    js("[...document.querySelectorAll('#plan .stop details.fold')].find(d => d.innerText.includes('Official sources')).querySelector('summary').click()")
    check("sources open on demand", js("document.querySelectorAll('#plan .stop details.fold[open] .sources a').length > 0"))
    shot("4-trip")
    no_sideways("trip")

    # Moving through the item rows with Tab alone must not change any answer or the plan (a dropdown's
    # blur used to re-fire its handler, which cleared the row's answer and replaced the trip).
    snapshot = ("JSON.stringify([...document.querySelectorAll('#review input:checked, #review .wrap-inner input')]"
                ".map(e => e.type === 'radio' ? e.value + ':' + e.checked : e.value))")
    before_answers, before_sign = js(snapshot), text_of("#plan .sign h2")
    js("document.querySelector('#row-0 .wrap-inner input').focus()")
    for _ in range(40):  # Tab until focus leaves the item list (stops before the visit-day box)
        key("Tab", "Tab", 9)
        time.sleep(0.12)
        if not js("!!(document.activeElement && document.activeElement.closest('#review'))"):
            break
    time.sleep(1.2)
    check("tabbing through the rows keeps every answer", js(snapshot) == before_answers, js(snapshot)[:200])
    check("tabbing through the rows keeps the plan", text_of("#plan .sign h2") == before_sign, text_of("#plan .sign h2"))
    key("Escape", "Escape", 27)
    js("document.activeElement && document.activeElement.blur()")
    time.sleep(0.5)

    # Same pile, two towns.
    wait("[...document.querySelectorAll('.compare-box button')].some(b => b.innerText.includes('Compare with Old Bridge Township'))",
         "the compare button")
    click("document.querySelector('#compare-btn')")
    wait("document.querySelectorAll('#compare-result .cmp-col').length === 2", "the two-town comparison")
    compare = text_of("#compare-result")
    check("comparison shows both towns", "Chesterfield Township" in compare and "Old Bridge Township" in compare)
    check("comparison shows the unresolved bags", "Needs checking" in compare and "bags" in compare, compare[-200:])
    check("comparison is announced", "same answers" in text_of("#dd-live"), text_of("#dd-live"))
    shot("5-compare")
    no_sideways("compare")

    click("[...document.querySelectorAll('.compare-box button')].find(b => b.innerText.includes('full plan'))")
    wait("document.querySelector('#plan .trip-where').innerText.includes('Old Bridge Township')", "Old Bridge's plan")
    time.sleep(0.9)
    check("the new town's plan is brought into view",
          js("(() => { const r = document.querySelector('#plan .sign').getBoundingClientRect(); "
             "return r.top >= -2 && r.top < window.innerHeight * 0.6; })()"),
          js("Math.round(document.querySelector('#plan .sign').getBoundingClientRect().top) + ' of ' + window.innerHeight"))
    check("the plan links to the comparison", js("!!document.querySelector('#plan .meta a[href=\"#compare\"]')"))
    check("town box follows the switch", "Old Bridge Township" in js("document.querySelector('#town input').value"))
    check("town note follows the switch", "Old Bridge Township" in text_of("#town-note"))
    check("day is kept across towns", DAY_LONG in text_of("#plan .trip-day"))
    check("Old Bridge leaves the bags unresolved", "Needs checking before you go" in text_of("#plan"))
    shot("6-old-bridge")

    def type_keys(text):
        for ch in text:
            code = f"Key{ch.upper()}"
            send("Input.dispatchKeyEvent", {"type": "keyDown", "key": ch, "code": code, "text": ch,
                                            "windowsVirtualKeyCode": ord(ch.upper())}, s)
            send("Input.dispatchKeyEvent", {"type": "keyUp", "key": ch, "code": code,
                                            "windowsVirtualKeyCode": ord(ch.upper())}, s)

    # A name two towns share: Enter must ask which one, not take the first town in the list.
    js("document.querySelector('#town input').focus()")
    time.sleep(0.3)
    type_keys("Lawrence")
    time.sleep(0.5)
    key("Enter", "Enter", 13)
    wait("document.querySelector('#town-note').innerText.includes('Choose one')", "the which-town question")
    check("a shared town name asks which town",
          js("[...document.querySelectorAll('.quick-pick label')].filter(l => l.innerText.includes('Lawrence Township')).length") == 2,
          text_of("#town-note")[:90])
    wait("document.querySelector('#plan .needs-more')", "the plan waiting for a town")
    check("no plan is shown until the town is chosen", "Choose your town" in text_of("#plan"), text_of("#plan")[:80])

    # A town OneTrip hasn't verified: directory only, and it says so. Typed key by key into a box
    # that already shows text: the first key replaces the old text.
    js("document.querySelector('#town input').focus()")
    time.sleep(0.3)
    type_keys("Cherry Hill")
    time.sleep(0.5)
    check("typing a town replaces the one shown", js("document.querySelector('#town input').value") == "Cherry Hill",
          js("document.querySelector('#town input').value"))
    check("the town list narrows as you type",
          js("(l => l.length >= 1 && l.every(li => li.innerText.toLowerCase().includes('cherry hill')))"
             "([...document.querySelectorAll('ul[class*=option] li')].filter(li => li.offsetParent !== null))"),
          js("[...document.querySelectorAll('ul[class*=option] li')].filter(li => li.offsetParent !== null)"
             ".map(li => li.innerText.trim()).slice(0, 4).join(' | ')"))
    key("Enter", "Enter", 13)
    wait("document.querySelector('#town-note').innerText.includes('Directory only')", "the directory-only note")
    wait("document.querySelector('#plan .sign-dir')", "the directory-only result")
    plan = text_of("#plan")
    check("directory-only town shows no stops or hours",
          js("document.querySelector('#plan .stop') === null && document.querySelector('#plan .visit-time') === null"))
    check("directory-only result says so", "Directory only" in plan and "doesn't cover this town's own policies" in plan)
    check("directory-only town in a confirmed county shows the county's drop-off, marked county level",
          "County level only" in plan and "Camden County hazardous waste drop-off" in plan and "Perina Boulevard" in plan)
    check("compare is hidden for a directory-only town", js("document.querySelector('.compare-box') === null || "
                                                             "document.querySelector('.compare-box').offsetParent === null"))
    shot("7-directory")
    no_sideways("directory")

    if reduced:
        check("reduced motion: rows don't animate",
              js("getComputedStyle(document.querySelector(':not(.item-row) > .item-row[id]')).animationName") == "none")
    check("no console-breaking state: buttons not left busy", js("document.querySelectorAll('.dd-busy').length") == 0)
except Exception as exc:  # report what was reached, then fail
    check("flow completed", False, str(exc)[:400])
    try:
        shot("error")
    except Exception:
        pass
finally:
    proc.kill()

print(json.dumps({"run": tag, "failed": failed, "checks": report}, indent=1))
sys.exit(1 if failed else 0)
