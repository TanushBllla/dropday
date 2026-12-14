"""Drive headless Chrome over --remote-debugging-pipe (stdlib only) to check DropDay's motion and focus.

Usage: python scripts/check_ui_motion.py OUT_DIR light|dark [--reduced]   (app must be running on port 7860)
Prints a JSON report; saves screenshots into OUT_DIR.
"""
import base64, json, os, subprocess, sys, tempfile

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
out_dir, theme = sys.argv[1], sys.argv[2]
reduced = "--reduced" in sys.argv
tag = f"{theme}{'-reduced' if reduced else ''}"

r_in, w_in = os.pipe()    # chrome reads commands from fd 3
r_out, w_out = os.pipe()  # chrome writes replies to fd 4
profile = tempfile.mkdtemp(prefix="cdp-")
args = [CHROME, "--headless=new", "--remote-debugging-pipe", "--no-first-run", "--disable-gpu",
        f"--user-data-dir={profile}", "about:blank"]


def child():
    os.dup2(r_in, 3); os.dup2(w_out, 4)


proc = subprocess.Popen(args, pass_fds=(3, 4), preexec_fn=child, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.close(r_in); os.close(w_out)
wfile, rfile = os.fdopen(w_in, "wb"), os.fdopen(r_out, "rb")
buf, msg_id = b"", 0


def send(method, params=None, session=None):
    global buf, msg_id
    msg_id += 1
    msg = {"id": msg_id, "method": method, "params": params or {}}
    if session:
        msg["sessionId"] = session
    wfile.write(json.dumps(msg).encode() + b"\0"); wfile.flush()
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
send("Emulation.setDeviceMetricsOverride", {"width": 375, "height": 812, "deviceScaleFactor": 2, "mobile": True}, s)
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


def shot(name, clip_js=None):
    params = {"format": "png"}
    if clip_js:
        box = js(clip_js)
        params["clip"] = {**box, "scale": 1}
        params["captureBeyondViewport"] = True
    data = send("Page.captureScreenshot", params, s)["data"]
    with open(os.path.join(out_dir, f"{name}.png"), "wb") as f:
        f.write(base64.b64decode(data))


def key(k, code, vk):
    for t in ("rawKeyDown", "keyUp"):
        send("Input.dispatchKeyEvent", {"type": t, "key": k, "code": code, "windowsVirtualKeyCode": vk}, s)


HELPERS = r"""
window.sleep = ms => new Promise(r => setTimeout(r, ms));
window.frame = () => new Promise(r => requestAnimationFrame(() => r()));
window.btn = t => [...document.querySelectorAll('button')].find(b => b.offsetParent && b.innerText.trim() === t);
window.pick = t => [...document.querySelectorAll('.quick-pick label')].find(l => l.offsetParent && l.innerText.trim() === t);
window.lum = c => { const v = c.match(/[\d.]+/g).slice(0, 3).map(x => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
window.contrast = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
window.arrivals = [];
document.addEventListener('animationstart', e => { if (e.animationName === 'dd-arrive')
  arrivals.push({t: Math.round(performance.now()), town: e.target.querySelector('.trip-where').textContent,
                 h2: e.target.querySelector('h2').textContent, cov: e.target.querySelector('.coverage')?.textContent || ''}); });
window.setTown = async v => { const i = document.querySelector('#town input'); i.focus(); i.value = v;
  i.dispatchEvent(new Event('input', {bubbles: true}));
  for (const t of ['keydown', 'keypress', 'keyup']) i.dispatchEvent(new KeyboardEvent(t, {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true})); };
window.settle = async (ms = 2500) => { await sleep(ms); };
window.where = () => document.querySelector('#plan .trip-where')?.textContent;
// Sample a quick-pick label every frame for 200 ms after clicking `click`; report contrast of `watch`.
window.sampleChoice = async (click, watch) => { pick(click).click(); const t0 = performance.now(), rows = [];
  while (performance.now() - t0 < 220) { await frame(); const l = pick(watch); const bg = getComputedStyle(l).backgroundColor;
    const fg = getComputedStyle(l.querySelector('span')).color; rows.push({t: Math.round(performance.now() - t0), bg, fg, c: +contrast(bg, fg).toFixed(2)}); }
  return {min: Math.min(...rows.map(r => r.c)), frames: rows.length, first: rows[0], last: rows.at(-1),
          worst: rows.reduce((a, b) => (b.c < a.c ? b : a))}; };
"""

report = {"run": tag}
js("new Promise(async r => { for (let i = 0; i < 60 && !document.querySelector('textarea'); i++) await new Promise(q => setTimeout(q, 250)); r(true); })")
js(HELPERS)
report["reduce_media"] = js("matchMedia('(prefers-reduced-motion: reduce)').matches")
js("""(async () => { const ta = document.querySelector('textarea');
  ta.value = 'a dead Chromebook\\nthe plastic bags my groceries came in\\nhalf a can of paint\\nbags';
  ta.dispatchEvent(new Event('input', {bubbles: true})); await sleep(300); btn('Suggest items').click(); await sleep(2500); })()""")

# 1. Choice confirmation: select, then switch to another choice (clears the first).
report["select_plastic"] = js("sampleChoice('Plastic bags', 'Plastic bags')")
js("sleep(600)")
report["status_after_select"] = js("pick('Plastic bags').closest('.item-row').innerText.split('\\n').filter(Boolean).slice(0, 3)")
report["clear_plastic"] = js("sampleChoice('Cardboard or paper', 'Plastic bags')")
js("sleep(600)")
js("pick('Plastic bags').click()")
js("sleep(700)")
shot(f"after-choice-{tag}", "(() => { const r = pick('Plastic bags').closest('.item-row').getBoundingClientRect(); return {x: 0, y: r.top + scrollY - 12, width: 375, height: r.height + 24}; })()")

# 2. Keyboard: focus moves onto the choices; the ring appears on the first frame.
js("pick('Plastic bags').closest('.item-row').scrollIntoView({block: 'center'})")
js("document.querySelector('textarea').focus()")
for _ in range(1):
    pass
report["focus_ring"] = js("""(async () => { const ta = document.querySelector('textarea'); ta.blur();
  const i = document.querySelector('#town input'); i.focus(); await frame();
  const cs = getComputedStyle(i); const card = getComputedStyle(i.closest('.block')).backgroundColor;
  return {el: 'town input', outline: cs.outlineColor + ' ' + cs.outlineWidth + ' ' + cs.outlineStyle,
          ring_vs_card: +contrast(cs.outlineColor, card).toFixed(2), border: cs.borderColor + ' ' + cs.borderWidth,
          border_vs_fill: +contrast(cs.borderColor, cs.backgroundColor).toFixed(2), running: i.getAnimations().length}; })()""")
# Real keyboard: Tab from the town box to the items box -> :focus-visible.
key("Tab", "Tab", 9)
report["tab_lands_on"] = js("(async () => { await frame(); const a = document.activeElement; const cs = getComputedStyle(a); return {tag: a.tagName, label: a.closest('label')?.innerText.split('\\n')[0] || a.getAttribute('aria-label') || '', focusVisible: a.matches(':focus-visible'), outline: cs.outlineColor + ' ' + cs.outlineWidth, transitions: a.getAnimations().length}; })()")
js("document.querySelector('textarea').scrollIntoView({block: 'center'})")
shot(f"after-focus-{tag}", "(() => { const r = document.querySelector('textarea').closest('.block').getBoundingClientRect(); return {x: 0, y: r.top + scrollY - 70, width: 375, height: r.height + 140}; })()")
js("document.activeElement.blur()")
# Unfocused input border, measured on the town input
report["input_border_resting"] = js("(() => { const i = document.querySelector('#town input'); const cs = getComputedStyle(i); return {border: cs.borderColor + ' ' + cs.borderWidth, vs_fill: +contrast(cs.borderColor, cs.backgroundColor).toFixed(2), vs_card: +contrast(cs.borderColor, getComputedStyle(i.closest('.block')).backgroundColor).toFixed(2)}; })()")

# 3. Plan, then switch towns: the summary marks the change once; counts are in the DOM immediately.
js("""(async () => { [...document.querySelectorAll('label')].find(l => l.offsetParent && l.innerText.trim() === 'Oil-based').click();
  await sleep(800); btn('Make my trip plan').click(); await sleep(2000); })()""")
report["first_plan"] = js("({where: where(), h2: document.querySelector('#plan h2').textContent, arrivals: arrivals.length})")
report["switch_to_old_bridge"] = js("""(async () => { const n = arrivals.length; let first = null, op = [];
  await setTown('08857'); const t0 = performance.now();
  while (performance.now() - t0 < 2500) { await frame(); const h = document.querySelector('#plan .trip-head');
    if (h && h.querySelector('.trip-where').textContent.startsWith('Old Bridge')) {
      if (!first) first = {t: Math.round(performance.now() - t0), h2: h.querySelector('h2').textContent,
        coverage: h.querySelector('.coverage')?.textContent, warn: h.querySelector('.visit-warn')?.textContent};
      op.push(+getComputedStyle(h).opacity); if (op.length > 30) break; } }
  return {first, opacity_frames: op.slice(0, 14), arrive_events: arrivals.slice(n)}; })()""")
js("document.querySelector('#plan .trip-head').scrollIntoView({block: 'start'})")
shot(f"after-old-bridge-summary-{tag}", "(() => { const r = document.querySelector('#plan .trip-head').getBoundingClientRect(); return {x: 0, y: r.top + scrollY - 16, width: 375, height: r.height + 32}; })()")

# 4. Same town, different day: no highlight.
report["day_change_same_town"] = js("""(async () => { const n = arrivals.length;
  const block = [...document.querySelectorAll('.block')].find(b => b.innerText.startsWith('Visit day'));
  const inp = block.querySelector('input'); inp.focus(); inp.click(); await sleep(300);
  const opt = [...document.querySelectorAll('ul.options li, [role=option]')].find(o => o.innerText.includes('Dec 12'));
  if (!opt) return {error: 'no Dec 12 option'};
  opt.dispatchEvent(new MouseEvent('mousedown', {bubbles: true})); opt.click(); await sleep(2500);
  return {where: where(), h2: document.querySelector('#plan h2').textContent, new_arrivals: arrivals.length - n}; })()""")
# 4b. Same town re-entered (08857 again): no highlight.
report["same_town_again"] = js("""(async () => { const n = arrivals.length; await setTown('08857'); await sleep(2500);
  return {where: where(), new_arrivals: arrivals.length - n}; })()""")

# 5. Rapid switching: four towns within ~200 ms; the latest wins.
report["rapid"] = js("""(async () => { const n = arrivals.length;
  for (const z of ['08515', '08648', '08515', '08857']) { await setTown(z); await sleep(60); }
  await sleep(4000);
  return {box: document.querySelector('#town input').value, note: document.querySelector('#town-note').innerText.split('.')[0],
          final_where: where(), final_h2: document.querySelector('#plan h2').textContent,
          arrive_events: arrivals.slice(n).map(a => a.town.split(',')[0] + ' / ' + a.h2)}; })()""")

print(json.dumps(report, indent=1))
send("Browser.close")
proc.wait(timeout=10)
