"""OneTrip web app (Gradio Blocks).

Flow: add items -> the model suggests what each one is -> the user confirms or
corrects it (and answers follow-up questions like paint type) -> the verified
rules for the person's town (data/rules*.json) build a trip plan grouped by facility.
Towns OneTrip hasn't verified get the official directory instead (data/nj/statewide.json).

Run with:  python app.py
"""

import html
import os
import time
import tempfile
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import quote_plus

import county_plan as cp
from before_after import ASSETS, before_after
import gradio as gr

import model as ml
import phone_link as phone
import photo as ph
import places as pl
import rules as rl

CONFIG = ml.load_config()  # settings and pre-fill rule chosen by train.py
MODEL = ml.train(settings=CONFIG["settings"])
POLICY = CONFIG["policy"]
PHOTO_MODEL = ph.load_enabled_model()  # None (manual selection) unless models/photo_enabled.json names a model
if PHOTO_MODEL is not None:  # load the image network now, so the first photo isn't slow
    from PIL import Image as _Image
    try:
        ph.vectorize(PHOTO_MODEL, _Image.new("RGB", (64, 64)))
    except Exception as err:  # e.g. PyTorch isn't installed: photos still work, labelled by hand
        print(f"Photo suggestions are off: {err}")
        PHOTO_MODEL = None
CHESTERFIELD, OLD_BRIDGE = "3400512670", "3402354705"  # Census town ids
RULESETS = {geoid: rl.load(rl.DATA / name) for geoid, name in pl.STATEWIDE["verified_towns"].items()}
RULES = RULESETS[CHESTERFIELD]  # item labels and questions are the same in every town's rules (tested)
HOOK_TOWNS = [RULESETS[g]["town"]["name"] for g in (CHESTERFIELD, OLD_BRIDGE) if g in RULESETS]  # the two-county demo
BY_COUNTY = {}  # county -> its verified towns, by name
for _g in sorted(RULESETS, key=lambda g: RULESETS[g]["town"]["name"]):
    BY_COUNTY.setdefault(RULESETS[_g]["town"]["county"], []).append(_g)
BURLINGTON = BY_COUNTY.get("Burlington County", [])
OCEAN = BY_COUNTY.get("Ocean County", [])
SUSSEX = BY_COUNTY.get("Sussex County", [])
GROUPED = dict(sorted(((c, t) for c, t in BY_COUNTY.items() if len(t) > 1), key=lambda ct: -len(ct[1])))  # counties listed as a count, not by name
MAX_ITEMS = 8
ITEM_CHOICES = [(info["label"], item_id) for item_id, info in RULES["items"].items()]
EXAMPLE = "a dead Chromebook\nthe plastic bags my groceries came in\nhalf a can of paint"
STALE_AFTER_DAYS = 90  # after this, the trip summary warns that the rules need re-checking
PLAN_PLACEHOLDER = '<p class="placeholder">Your trip shows up here after you press Make my trip plan.</p>'


# ---------- text helpers ----------

def today():
    """Today's date. One function so tests can pin it."""
    return date.today()


def esc(text):
    """Escape text shown inside HTML (user input is shown back on the page)."""
    return html.escape(str(text), quote=False)


def label(item_id):
    return RULES["items"][item_id]["label"]


def format_time(hhmm):
    if hhmm == "24:00":
        return "midnight"
    hour, minute = map(int, hhmm.split(":"))
    suffix = "AM" if hour < 12 else "PM"
    return f"{hour % 12 or 12}:{minute:02d} {suffix}"


def format_hours(regular_hours):
    """{'Tue': [['07:30','19:30']], ...} -> 'Tue, Thu 7:30 AM–7:30 PM; Sat, Sun 8:00 AM–3:00 PM'"""
    if all(regular_hours.get(day) == [["00:00", "24:00"]] for day in rl.DAYS):
        return "Open 24 hours, 7 days"
    by_time = {}
    for day in rl.DAYS:
        for start, end in regular_hours.get(day, []):
            by_time.setdefault((start, end), []).append(day)
    return "; ".join(
        f"{', '.join(days)} {format_time(start)}–{format_time(end)}"
        for (start, end), days in by_time.items()
    )


ICONS = {  # one small stroke set, drawn in the text color
    "check": '<circle cx="12" cy="12" r="9"/><path d="m8 12.4 2.8 2.8L16 9.7"/>',
    "alert": '<path d="M12 4 2.8 19.5h18.4z"/><path d="M12 10v4.5M12 17.1v.2"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.7v.2"/>',
    "pin": '<path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.3"/>',
    "calendar": '<rect x="3.5" y="5" width="17" height="15.5" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
    "home": '<path d="m3.5 11 8.5-7 8.5 7"/><path d="M5.5 9.8V20h13V9.8"/>',
    "book": '<path d="M5 4.5h11a3 3 0 0 1 3 3V20H8a3 3 0 0 1-3-3z"/><path d="M5 17a3 3 0 0 1 3-3h11"/>',
    "swap": '<path d="M4 8h14l-3.5-3.5M20 16H6l3.5 3.5"/>',
    "up-left": '<path d="M17 19 7 9M7 16V9h7"/>',
    "up-right": '<path d="M7 19 17 9M10 9h7v7"/>',
    "camera": '<path d="M4 8h3.2l1.6-2.5h6.4L16.8 8H20v11H4z"/><circle cx="12" cy="13.2" r="3.2"/>',
    "list": '<path d="M8.5 7h11M8.5 12h11M8.5 17h11M4.5 7v.1M4.5 12v.1M4.5 17v.1"/>',
}


def icon(name):
    return ('<svg class="ic" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" '
            f'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


def live_rows(texts):
    """(row number, text) for every row still on the page. A removed row is kept as None so the
    other rows stay in their slots."""
    return [(i, t) for i, t in enumerate(texts or []) if t is not None]


def link(url, text):
    return f'<a href="{html.escape(url)}" target="_blank" rel="noopener">{esc(text)}</a>'


def directions_link(address):
    return "https://www.google.com/maps/dir/?api=1&destination=" + quote_plus(address)


def source_links(source_ids, sources=None):
    """Official sources, folded away until the person opens them."""
    sources = sources or RULES["sources"]
    if not source_ids:
        return ""
    parts = []
    for sid in dict.fromkeys(source_ids):  # keep order, drop repeats
        src = sources[sid]
        parts.append(f"{link(src['url'], src['title'])} (checked {src['last_checked']})")
    n = f"{len(parts)} source" + ("" if len(parts) == 1 else "s")
    return (f'<details class="fold"><summary><h4>Official sources</h4><span class="fold-n">{n}</span></summary>'
            '<p class="sources">Sources: ' + "; ".join(parts) + "</p></details>")


def describe(entry):
    name = f"“{entry['text']}” → {entry['label']}" if entry["text"] else entry["label"]
    return esc(f"{name} ({entry['detail'].lower()})" if entry.get("detail") else name)


# ---------- step 2: confirm matches ----------

TAGS = {
    "matched": ("✓ Matched", "status-ok"),
    "ready": ("✓ Ready", "status-ok"),
    "detail": ("Needs one detail", "tag-ask"),
    "clarify": ("Needs clarification", "tag-ask"),
    "split": ("More than one item?", "tag-ask"),
    "unsupported": ("Not covered yet", "tag-off"),
}


def row_card(heading, tag, note):
    text, cls = TAGS[tag]
    badge = cls if cls == "status-ok" else f"tag {cls}"  # a badge only when the person must act
    return (f'<div class="item-head"><p class="item-name">{heading}</p>'
            f'<span class="{badge}">{text}</span></div><p class="item-note">{note}</p>')


def row_hint(text, s):
    heading = esc(f"“{text}”")
    best = f"<strong>{esc(label(s['label']))}</strong>"
    score = f"model score {s['score']:.2f}"  # a ranking score, not a chance of being right
    if s["reason"] == "ambiguous_term":
        options = " or ".join(f"<strong>{esc(label(c))}</strong>" for c in s["choices"])
        return row_card(heading, "clarify", f"This could mean {options}, and they go to different places. Tap the one that fits.")
    if s["reason"] == "multi_item":
        options = " and ".join(f"<strong>{esc(label(c))}</strong>" for c in s["choices"])
        return row_card(heading, "split", f"This line seems to name more than one item ({options}), and they "
                        "can go to different places. Put each item on its own line in step 1 and press "
                        "<strong>Suggest items</strong> again. If it's really one item, tap it below.")
    if s["reason"] == "aerosol":
        return row_card(heading, "clarify", "What's in the can, and is it empty? Spray paint is <strong>Paint</strong>. "
                        "Bug spray, cleaners and other chemicals are <strong>Household chemicals</strong>. "
                        "For an empty can or anything else, pick <strong>Something else</strong>: OneTrip has no "
                        "verified local rule for empty spray cans, so it will tell you who to ask.")
    if s["reason"] == "unsupported_close":
        item = next(c for c in s["choices"] if c != "not_supported")
        return row_card(heading, "clarify", f"OneTrip can't tell if this is <strong>{esc(label(item))}</strong> or something "
                        "it doesn't cover yet. Tap the one that fits: if it's neither, pick <strong>Something else</strong>.")
    if s["reason"] in ("lookalike_pair", "small_margin"):
        first, second = (f"<strong>{esc(label(c))}</strong>" for c in s["choices"][:2])
        return row_card(heading, "clarify", f"OneTrip can't tell if this is {first} or {second}. Tap the one that fits.")
    if not s["preselect"]:
        return row_card(heading, "clarify", "OneTrip won't guess this one. Tap the closest match, or choose from the full list.")
    if s["label"] == "not_supported":
        return row_card(heading, "unsupported", f"This looks like something OneTrip doesn't cover yet ({score}). Pick an item below if it's one of these.")
    if rl.question(RULES, s["label"]):
        return row_card(heading, "detail", f"OneTrip suggests {best} ({score}). Answer the question below so it knows where this goes.")
    return row_card(heading, "matched", f"OneTrip suggests {best} ({score}). Change it below if that's wrong.")


def chosen_hint(texts, i, item_id, detail):
    """The row's note after the user picks an item or answers its question."""
    heading = esc(f"“{texts[i]}”") if i < len(texts) and texts[i] else f"Item {i + 1}"
    if not item_id:
        return row_card(heading, "clarify", "Choose what it is below.")
    if item_id == "not_supported":
        return row_card(heading, "unsupported", "OneTrip won't add this to your trip. It will tell you who to ask instead.")
    if rl.question(RULES, item_id) and not detail:
        return row_card(heading, "detail", f"You chose <strong>{esc(label(item_id))}</strong>. Answer the question below so OneTrip knows where this goes.")
    chosen = label(item_id) + (f" ({detail.lower()})" if detail else "")
    return row_card(heading, "ready", f"You chose <strong>{esc(chosen)}</strong>.")


def quick_update(choices):
    """One-tap buttons with the likely answers. Shown only when OneTrip asks instead of guessing."""
    if not choices:
        return gr.update(visible=False, value=None, choices=[])
    if "not_supported" not in choices:
        choices = [*choices, "not_supported"]
    return gr.update(visible=True, value=None, choices=[(label(c), c) for c in choices])


def detail_update(item_id):
    """Show the follow-up question (e.g. paint type) only for items that need one."""
    if item_id and rl.question(RULES, item_id):
        return gr.update(visible=True, label=rl.question(RULES, item_id),
                         choices=rl.detail_options(RULES, item_id), value=None)
    return gr.update(visible=False, value=None)


def show_rows(texts, hints, values, choices, status):
    """Build the updates for every row slot: visible rows first, the rest hidden."""
    groups, hint_htmls, dropdowns, radios, quicks = [], [], [], [], []
    for i in range(MAX_ITEMS):
        visible = i < len(texts)
        groups.append(gr.update(visible=visible))
        hint_htmls.append(gr.update(value=hints[i] if visible else ""))
        dropdowns.append(gr.update(value=values[i] if visible else None))
        radios.append(detail_update(values[i] if visible else None))
        quicks.append(quick_update(choices[i] if visible else []))
    return ([texts, status, PLAN_PLACEHOLDER] + groups + hint_htmls + dropdowns + radios + quicks
            + [gr.update(visible=True), gr.update(visible=bool(texts)), gr.update(visible=False),
               gr.update(visible=bool(texts))])


def suggest_items(text):
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    if not lines:  # nothing typed: keep whatever rows are already there and say what's missing
        return ([gr.update(), "Type at least one item, one per line, or use **Pick items from a list instead**."]
                + [gr.update()] * (1 + 5 * MAX_ITEMS + 4))
    status = ("Check each item and answer any questions. Pressing **Make my trip plan** "
              "confirms the items as they're shown.")
    if len(lines) > MAX_ITEMS:
        status = f"OneTrip plans up to {MAX_ITEMS} items at a time, so only the first {MAX_ITEMS} are below. " + status
        lines = lines[:MAX_ITEMS]
    suggestions = [ml.suggest(MODEL, line, POLICY) for line in lines]
    hints = [row_hint(line, s) for line, s in zip(lines, suggestions)]
    values = [s["label"] if s["preselect"] else None for s in suggestions]
    return show_rows(lines, hints, values, [s["choices"] for s in suggestions], status)


def items_feedback(text):
    """The message under the items box when Suggest items is pressed with nothing typed."""
    if (text or "").strip():
        return ""
    return (f'<p class="field-error" role="alert">{icon("alert")}<span>Type at least one item first, one per line. '
            "Or use one of the two buttons below.</span></p>")


def append_row(texts, text, hint, value, choices, status):
    """Add one row after the existing ones, leaving their answers untouched."""
    texts = list(texts)
    free = [k for k, t in enumerate(texts) if t is None]  # slots left by removed rows
    if len(texts) < MAX_ITEMS:
        i = len(texts)
        texts.append(text)
    elif free:
        i = free[0]
        texts[i] = text
    else:
        return row_noop(texts, f"OneTrip plans up to {MAX_ITEMS} items at a time. Remove one to add another.")
    updates = [[gr.update()] * MAX_ITEMS for _ in range(5)]
    updates[0][i] = gr.update(visible=True)
    updates[1][i] = gr.update(value=hint(texts, i))
    updates[2][i] = gr.update(value=value)
    updates[3][i] = detail_update(value)
    updates[4][i] = quick_update(choices)
    return ([texts, status, gr.update()] + [u for group in updates for u in group]
            + [gr.update(visible=True), gr.update(visible=True), gr.update(visible=False), gr.update(visible=True)])


def row_noop(texts, message):
    """Leave every row as it is and show a message in the review step."""
    return ([list(texts), message, gr.update()] + [gr.update()] * (5 * MAX_ITEMS)
            + [gr.update(visible=True)] + [gr.update()] * 3)


def add_typed(text, texts):
    """The review step's "Add another item" box: one new line, suggested like the others."""
    line = (text or "").strip()
    if not line:
        return row_noop(texts, "Type the item first, for example **old towels**.") + [gr.update()]
    s = ml.suggest(MODEL, line, POLICY)
    out = append_row(texts, line, lambda t, i: row_hint(line, s), s["label"] if s["preselect"] else None,
                     s["choices"], "Added. Check it below with the others.")
    added = len(live_rows(out[0])) > len(live_rows(texts))
    return out + [gr.update(value="") if added else gr.update()]


def remove_row(i, texts):
    """Take one row off the page. Outputs: rows, then that row's group, note, item, question and
    one-tap buttons, then the plan button and the review message."""
    texts = list(texts)
    if i < len(texts):
        texts[i] = None
    while texts and texts[-1] is None:
        texts.pop()
    left = bool(live_rows(texts))
    message = "Removed." if left else "No items left. Add one below, or type a new list in step 2."
    return (texts, gr.update(visible=False), gr.update(value=""), gr.update(value=None),
            gr.update(visible=False, value=None), gr.update(visible=False, value=None, choices=[]),
            gr.update(visible=left), message)


def review_status(texts, *values):
    """One line above the rows: how many items are ready and how many still need an answer."""
    confirmed, missing = confirm_items(texts, values)
    total = len(confirmed) + len(missing)
    if not total:
        return ""
    if missing:
        verb = "needs" if len(missing) == 1 else "need"
        return (f'<p class="review review-ask" data-dd-announce="review">{icon("alert")}<span><strong>'
                f'{count(missing)} still {verb} an answer.</strong> {len(confirmed)} of {total} ready.</span></p>')
    ready = "Your item is ready." if total == 1 else f"All {total} items are ready."
    return (f'<p class="review review-ok" data-dd-announce="review">{icon("check")}<span><strong>{ready}</strong> '
            "Pick a visit day below, then make your plan.</span></p>")


def add_item(texts):
    """Manual mode: reveal one more empty row the user fills in from the list."""
    return append_row(texts, "", lambda t, i: chosen_hint(t, i, None, None), None, [],
                      "Choose what each item is and answer any questions, then press **Make my trip plan**.")


# ---------- photo path: one item per photo, a suggestion only ----------

def photo_hint(s):
    """The row note for a photo. The photo only suggests a category; the person confirms it."""
    def hint(texts, i):
        heading = esc(f"“{texts[i]}”")
        retry = ("Or type a description in step 1 and press <strong>Suggest items</strong> "
                 "(that starts the list over).")
        if s["status"] == "no_model":
            return row_card(heading, "clarify", "Photo suggestions aren't turned on yet, so OneTrip won't guess from "
                            "the photo. Choose what it is below. " + retry)
        if s["status"] == "spray_can":
            return row_card(heading, "clarify", "This looks like a spray can. A photo can't show what's in it or "
                            "whether it's empty, so tap <strong>Aerosol or spray can</strong> below and OneTrip "
                            "will ask.")
        score = f"photo score {s['ranked'][0][1]:.2f}"  # a ranking score, not a chance of being right
        if s["status"] == "sure":
            best = f"<strong>{esc(label(s['preselect']))}</strong>"
            if rl.question(RULES, s["preselect"]):
                return row_card(heading, "detail", f"The photo looks like {best} ({score}). A photo can't show "
                                "the type, so answer the question below. Change it if that's wrong.")
            return row_card(heading, "matched", f"The photo looks like {best} ({score}). Change it below if that's wrong.")
        options = " or ".join(f"<strong>{esc(label(c))}</strong>" for c in s["choices"]) or "something else"
        return row_card(heading, "clarify", f"OneTrip isn't sure from the photo. It might be {options}. Tap the one "
                        "that fits, or choose from the full list. " + retry)
    return hint


def forget_upload(path):
    """Delete the uploaded file (and its folder if now empty) as soon as it's been read."""
    try:
        p = Path(path)
        p.unlink(missing_ok=True)
        p.parent.rmdir()
    except OSError:
        pass


def add_photo(path, texts):
    """One photo -> one new editable row. Outputs: the row updates, then the cleared photo box."""
    if not path:
        return [gr.update()] * (3 + 5 * MAX_ITEMS + 4) + [gr.update()]  # the box was cleared
    try:
        img = ph.load_image(path)
    except Exception:
        img = None
    finally:
        forget_upload(path)
    if img is None:
        return ([list(texts), "OneTrip couldn't open that photo. Try a JPG or PNG, or type the item instead.",
                 gr.update()] + [gr.update()] * (5 * MAX_ITEMS + 4) + [gr.update(value=None)])
    return add_image(img, texts) + [gr.update(value=None)]


def add_image(img, texts, where="The photo"):
    """One opened photo -> one new editable row with the photo's suggestion."""
    s = ph.suggest(PHOTO_MODEL, img)
    name = f"Photo {sum(1 for t in texts if t and t.startswith('Photo ')) + 1}"
    status = (f"Check the photo's suggestion below and answer any questions. {where} has already been deleted. "
              "Pressing **Make my trip plan** confirms the items as they're shown.")
    return append_row(texts, name, photo_hint(s), s["preselect"], s["choices"], status)


# ---------- phone camera link: a QR code on the computer, photos sent from the phone ----------

PHONE_PORT = int(os.environ.get("GRADIO_SERVER_PORT", "7860"))


def start_pairing():
    """A pairing code and QR code for this computer page (phone mode only)."""
    code = phone.new_code()
    if phone.public_url:  # Gradio share link: works from any network, and over https
        url = f"{phone.public_url.rstrip('/')}/phone?pair={code}"
        where = "It works on Wi-Fi or cellular data."
    else:
        ip = phone.lan_address()
        url = f"http://{ip}:{PHONE_PORT}/phone?pair={code}" if ip else None
        where = "Your phone needs to be on the same Wi-Fi as this computer."
    if url is None:
        return code, ('<div class="phone-card"><p>OneTrip can\u2019t find this computer on a Wi-Fi network, so a phone '
                      "can't reach it. Connect to Wi-Fi and reload the page.</p></div>")
    return code, (f'<div class="phone-card"><div class="phone-qr" role="img" aria-label="QR code that opens the '
                  f'phone camera page">{phone.qr_svg(url)}</div><div><p class="phone-h">{icon("camera")}Use your '
                  "phone's camera</p><p>Scan this with your phone's camera. " + where + " Each photo you take shows up "
                  "here as a new item a second or two later.</p>"
                  f'<p class="phone-url">Or type <span>{esc(url)}</span></p></div></div>')


def phone_poll(code):
    """Timer tick: a new value only when a phone photo is waiting (so nothing else runs otherwise)."""
    return time.time() if phone.waiting(code) else gr.skip()


def pull_phone_photo(code, texts):
    """Add the oldest waiting phone photo as a new row."""
    img = phone.take(code)
    if img is None:
        return [gr.update()] * (3 + 5 * MAX_ITEMS + 4)
    return add_image(img, texts, where="The phone photo")


def phone_page_load(request: gr.Request):
    code = request.query_params.get("pair", "") if request else ""
    if phone.known(code):
        msg = ('<p class="phone-ok">Connected to your computer.</p><p>Tap the box below and choose '
               "<strong>Take Photo</strong>. One item per photo. Each photo goes to the item list on your computer.</p>")
    else:
        msg = ('<p class="field-error">This link has expired or isn\u2019t from this computer. Scan the QR code on the '
               "computer again.</p>")
    return code, msg


def send_phone_photo(path, code, sent):
    """Phone side: open the photo, hand it to the computer page, delete the upload."""
    if not path:
        return gr.update(), gr.update(), sent
    try:
        img = ph.load_image(path)
    except Exception:
        img = None
    finally:
        forget_upload(path)
    if img is None:
        return "<p class=\"field-error\">That photo couldn't be opened. Try again.</p>", gr.update(value=None), sent
    if not phone.put(code, img):
        return ('<p class="field-error">This link has expired, or too many photos are waiting. Scan the QR code on '
                "the computer again.</p>"), gr.update(value=None), sent
    sent += 1
    return (f'<p class="phone-ok">Sent {sent} photo{"s" if sent > 1 else ""} to your computer.</p>'
            "<p>Take another, or go back to the computer to check each item.</p>"), gr.update(value=None), sent


# ---------- where: town or ZIP (New Jersey only, never a street address) ----------

def town_note(kind, chip, body):
    """The line under the town box. kind: ok (verified), dir (directory only) or ask (needs a fix)."""
    mark = {"ok": "check", "dir": "book", "ask": "alert"}[kind]
    return (f'<div class="cov cov-{kind}" data-dd-announce="town"><span class="chip chip-{kind}">{icon(mark)}{chip}</span>'
            f"<p>{body}</p></div>")


def town_status(geoid):
    if not geoid:
        return ""
    name = f"<strong>{esc(pl.label(geoid))}.</strong>"
    if pl.is_verified(geoid):
        return town_note("ok", "Verified town", f"{name} OneTrip has verified trip planning here: "
                         "stops, hours and visit days come from official local rules.")
    program = pl.county_program(geoid)
    if cp.plannable(program, today()):
        return town_note("dir", "County level only", f"{name} OneTrip hasn't verified this town yet. It can plan a "
                         "trip for the hazardous waste items your county's drop-off takes, and points you to the "
                         "official directory for everything else.")
    county_too = pl.county_confirmed(program, today())
    waiting = pl.county_waiting(program, today())
    return town_note("dir", "Directory only", f"{name} OneTrip hasn't verified this town yet. Instead of planning stops, it "
                     + ("shows your county's confirmed hazardous waste drop-off and points you to the official directory."
                        if county_too else
                        "shows your county's hazardous waste program (no upcoming dates posted yet) and points you to the "
                        "official directory." if waiting else "points you to the official directory."))


def resolve_town(query):
    """Town-or-ZIP box -> (town id or None, status text, town picker update)."""
    result = pl.search(query)
    hide = gr.update(visible=False, choices=[], value=None)
    if result["status"] == "found":
        geoid = result["candidates"][0]
        return geoid, town_status(geoid), hide
    if result["status"] == "ambiguous":
        what = "ZIP code covers" if query.strip().isdigit() else "name matches"
        return (None, town_note("ask", "Choose one", f"That {what} more than one town. Choose yours below."),
                gr.update(visible=True, value=None, choices=[(pl.label(g), g) for g in result["candidates"]]))
    if result["status"] == "empty":
        return None, town_note("ask", "Town needed", "Type a New Jersey town or ZIP code."), hide
    return (None, town_note("ask", "Not found", f"No New Jersey town or ZIP code matches “{esc(query.strip())}”. "
                            "Check the spelling, or try your 5-digit ZIP code."), hide)


def choose_town(geoid):
    return geoid, town_status(geoid), gr.update(visible=False)


def on_town(value):
    """The town box is a searchable list that also takes a typed name or ZIP code.
    Returns the town id, the coverage note, the "which town?" picker, and the box itself."""
    if value in pl.TOWNS:
        return value, town_status(value), gr.update(visible=False, choices=[], value=None), gr.update()
    geoid, note, picker = resolve_town(value if isinstance(value, str) else "")
    return geoid, note, picker, (gr.update(value=geoid) if geoid else gr.update())


def other_town(town):
    """The verified town to compare with: the other county's demo town, so the two plans come from different
    rules (Old Bridge for every Burlington town, Chesterfield for Old Bridge). None when there isn't one."""
    pick = CHESTERFIELD if town == OLD_BRIDGE else OLD_BRIDGE
    return pick if pick in RULESETS and pick != town else next((g for g in RULESETS if g != town), None)


def demo_day():
    """The visit day for the two-town example: Old Bridge's next published paint day that is still
    on the day list. '' (any day) when none is left."""
    dates = RULESETS[OLD_BRIDGE]["items"]["paint"]["options"]["Oil-based"]["only_dates"]
    offered = {value for _, value in day_choices()}
    upcoming = sorted(d for d in dates if d >= today().isoformat() and d in offered)
    return upcoming[0] if upcoming else ""


def load_example():
    """Fill the items box with the example pile and set the example's visit day."""
    return EXAMPLE, gr.update(value=demo_day())


def suggest_example():
    out = suggest_items(EXAMPLE)
    day = demo_day()
    other = pl.town_name(other_town(CHESTERFIELD))
    when = (f"The visit day is set to **{day_label(date.fromisoformat(day))}**, the next day {other} takes paint. "
            if day else "")
    out[1] = (f"Example pile loaded. {when}Answer the paint question, press **Make my trip plan**, then "
              f"press **Compare with {other}** to see the same pile under another town's rules.")
    return out


# ---------- step 3: view your trip ----------

def day_choices(today_override=None):
    """'Any day' plus the next six weeks. Past dates are never offered."""
    start = today_override or today()
    days = [start + timedelta(days=i) for i in range(42)]
    return [("Any day (show regular hours)", "")] + [(day_label(d), d.isoformat()) for d in days]


def day_label(day):
    return f"{day:%a}, {day:%b} {day.day}"


def later_event_note(facility, day, fallback, lead="Next"):
    """For a one-day event past the two-month window: name its published date instead of saying there is none."""
    later = sorted(d for d in facility.get("event_dates", {}) if d > day.isoformat())
    if not later:
        return fallback
    when = date.fromisoformat(later[0])
    return f"{lead} published date: {day_label(when)}, {when.year}, {times(facility['event_dates'][later[0]])}, more than two months away."


def parse_day(day_iso):
    """The chosen visit day, or None. Days before today are refused."""
    if not day_iso:
        return None
    day = date.fromisoformat(day_iso)
    if day < today():
        raise ValueError("past day")
    return day


def confirm_items(texts, values):
    """Split the rows into confirmed items and the answers still missing."""
    items, details = values[:MAX_ITEMS], values[MAX_ITEMS:]
    confirmed, missing = [], []
    for i, text in live_rows(texts):
        name = esc(f"“{text}”") if text else f"Item {i + 1}"
        jump = f' <a class="dd-jump" href="#row-{i}">Answer it</a>'
        if not items[i]:
            missing.append(f"<li><strong>{name}</strong>: choose what it is.{jump}</li>")
        elif rl.question(RULES, items[i]) and not details[i]:
            missing.append(f"<li><strong>{name}</strong>: {esc(rl.question(RULES, items[i]))}{jump}</li>")
        else:
            confirmed.append({"text": text, "item": items[i], "detail": details[i], "row": i})
    return confirmed, missing


def needs_more(title, body, items=()):
    return (f'<section class="needs-more" role="alert"><h2>{icon("alert")}{title}</h2><p>{body}</p>'
            + (f"<ul>{''.join(items)}</ul>" if items else "") + "</section>")


def make_plan(texts, town, day_iso, *values):
    if not live_rows(texts):
        return '<p class="placeholder">Add at least one item first.</p>'
    if not town:
        return needs_more("Choose your town", "Pick your town in step 1 so OneTrip knows which local rules apply. "
                          '<a class="dd-jump" href="#town">Go to the town box</a>')
    try:
        day = parse_day(day_iso)
    except ValueError:
        return needs_more("Pick another day", "That day has passed. Choose a visit day from today on. "
                          '<a class="dd-jump" href="#day">Go to the visit day</a>')
    confirmed, missing = confirm_items(texts, values)
    if missing:
        return needs_more("Almost there", "OneTrip needs one more answer for these items. Your other answers are kept.", missing)
    if town not in RULESETS:
        return format_directory(town, confirmed, day)
    rules = RULESETS[town]
    return format_plan(rl.build_plan(rules, confirmed, day, today()), rules)


def rules_checked(rules=None):
    """The oldest last-checked date among a town's official sources, and how many days ago it was."""
    oldest = min(date.fromisoformat(src["last_checked"]) for src in (rules or RULES)["sources"].values())
    return oldest, (today() - oldest).days


def count(entries):
    return f"{len(entries)} item" + ("" if len(entries) == 1 else "s")


def bullet_list(items, cls=""):
    items = list(items)
    return f'<ul class="{cls}">' + "".join(f"<li>{item}</li>" for item in items) + "</ul>" if items else ""


def times(hours):
    return ", ".join(f"{format_time(s)}–{format_time(e)}" for s, e in hours)


def item_name(entry):
    """Short phrase for a confirmed item: what the person typed, else the item type."""
    return esc(entry["text"] or entry["label"])


def item_kind(entry):
    return esc(entry["label"] + (f", {entry['detail'].lower()}" if entry.get("detail") else ""))


def next_event(stop):
    """The earliest upcoming date among a stop's items (for one-day events and set-day items)."""
    dates = [e["next_date"] for e in stop["items"] if e.get("next_date")]
    return min(dates, key=lambda n: n[0]) if dates else (None, None)


def visit_block(stop, day, first):
    """Visit time first: the verified day window, or clearly labeled regular hours or event date."""
    f = stop["facility"]
    notes = bullet_list((esc(n) for n in f["schedule_notes"]), "schedule-notes")
    if day is None and "event_dates" in f:
        when, status = next_event(stop)
        return (f'<p class="visit-time">{day_label(when)}: {times(status["hours"])}</p>'
                '<p class="visit-label">One-day event. Pick that day above to plan the trip around it.</p>' + notes)
    if day is None:
        lines = "<br>".join(esc(p) for p in format_hours(f["regular_hours"]).split("; "))
        return (f'<p class="visit-time">{lines}</p><p class="visit-label">Regular hours. '
                "Pick a visit day above to check published closures.</p>" + notes)
    status = stop["status"]
    out = f'<p class="visit-time">{day_label(day)}: {times(status["hours"])}</p>'
    if status["status"] == "uncertain":
        reason = status["reason"]
        out += f'<p class="visit-warn" role="note">{esc(reason[:1].upper() + reason[1:])}. Call or check before you go.</p>'
    elif not f.get("closures_checked", True):
        out += ('<p class="visit-warn" role="note">Regular hours. OneTrip hasn\'t checked this site\'s holiday '
                "closures, so call or check before you go.</p>")
    else:
        kind = "Scheduled one-day event." if "event_dates" in f else "Regular hours, no published closure that day."
        out += f'<p class="visit-label">{kind}' + (" This stop closes first, so go here first." if first else "") + "</p>"
    return out + notes


def bring_line(entry, day):
    line = (f'<strong>{item_name(entry)}</strong> <span class="kind">({item_kind(entry)})</span>'
            f'<span class="why">{esc(entry["why"])}</span>')
    if day is None and entry.get("only_dates") and entry.get("next_date"):
        when, status = entry["next_date"]
        line += f'<span class="why"><strong>Only on set days.</strong> Next: {day_label(when)}, {times(status["hours"])}.</span>'
    # A real checkbox, so people can tick items off as they load the car. It isn't saved anywhere.
    return (f'<label class="tick"><input type="checkbox" aria-label="Packed: {html.escape(entry["text"] or entry["label"])}">'
            f"<span>{line}</span></label>")


def stop_block(n, stop, day, first, rules):
    f = stop["facility"]
    before = list(f["eligibility"]) + list(f["prep"]) + [p for e in stop["items"] for p in e.get("prep", [])]
    before_cls = "before" if f.get("eligibility_known", True) else "before unknown"
    phone = f'<br>Phone {esc(f["phone"])}' if f["phone"] else ""
    item_sources = [sid for e in stop["items"] for sid in e["sources"]]
    rules_n = f"{len(before)} rule" + ("" if len(before) == 1 else "s")
    before_html = (f'<details class="fold" open><summary><h4>Before you go</h4><span class="fold-n">{rules_n}</span>'
                   f'</summary>{bullet_list((esc(b) for b in before), before_cls)}</details>' if before else "")
    return (f'<section class="stop"><span class="stop-mark" aria-hidden="true">{n}</span><div class="stop-body">'
            f'<p class="stop-num">Stop {n}</p><h3>{esc(f["name"])}</h3>'
            + visit_block(stop, day, first)
            + f'<h4>Bring</h4>{bullet_list((bring_line(e, day) for e in stop["items"]), "bring")}'
            + before_html
            + f'<h4>Where</h4><p class="addr">{esc(f["address"])}{f'<br><span class="muted">{esc(f["where"])}</span>' if f["where"] else ""}{phone}</p>'
            + f'<p class="directions">{icon("pin")}{link(directions_link(f["address"]), "Directions in Google Maps")}</p>'
            + source_links(f["sources"] + item_sources, rules["sources"]) + "</div></section>")


def summary_block(plan, rules):
    stops, day = plan["stops"], plan["day"]
    county_only = rules.get("scope") == cp.SCOPE
    plural = "" if len(stops) == 1 else "s"
    lead = "County-level drop-off trip" if county_only else "Your trip"
    title = f"{lead} for {day_label(day)}: {len(stops)} stop{plural}" if day else f"{lead}: {len(stops)} stop{plural}"
    routed = sum(len(s["items"]) for s in stops) + len(plan["home"])
    total = routed + len(plan["check_first"]) + sum(len(s["items"]) for s in plan["not_this_day"])
    day_text = day_label(day) if day else "Any day (regular hours)"
    meter = "".join(f'<i class="{"on" if k < routed else "off"}" style="--i:{k}"></i>' for k in range(total))
    basis = ("using the county program's official pages (county level only)." if county_only
             else "using verified local rules.")
    said = (f"{'County-level drop-off' if county_only else 'Trip'} plan for {rules['town']['name']}, {day_text}: "
            f"{len(stops)} stop{plural}, {routed} of {total} placed.")
    out = [f'<div class="sign{" sign-svc" if county_only else ""}"><div class="sign-ctx"><p class="trip-where">{icon("pin")}{esc(rules["town"]["name"])}, '
           f'{esc(rules["town"]["county"])}</p><p class="trip-day">{icon("calendar")}{day_text}</p></div>'
           f'<h2>{title}</h2>',
           f'<p class="coverage"><span class="meter" aria-hidden="true">{meter}</span>'
           f'<strong>{routed} of {count(range(total))} placed</strong> {basis}</p>'
           f'<span class="sr-only" data-dd-announce="trip">{esc(said)}</span>']
    notes_from = len(out)  # everything after this is a notice, shown under the sign
    if county_only:
        out.append(f'<p class="visit-warn county-only" role="note"><strong>County level only.</strong> OneTrip hasn\'t '
                   f"verified {esc(rules['town']['name'])}. This trip covers only the items "
                   f"{esc(rules['town']['county'])}'s program lists as accepted at its year-round site. Your town's own drop-off site and "
                   "curbside rules aren't checked here, so everything else is under “Needs checking”.</p>")
    weekly = [s for s in stops if "event_dates" not in s["facility"]]
    events = [s for s in stops if "event_dates" in s["facility"]]
    if not stops:
        out.append("<p class=\"when\">No stop on this trip. See below for what to do with each item.</p>")
    elif day and plan["day_windows"]:
        start, end = plan["day_windows"][0]
        both = "both stops are" if len(stops) == 2 else f"all {len(stops)} stops are"
        out.append(f'<p class="when">Go between <strong>{format_time(start)} and {format_time(end)}</strong>, '
                   f"when {both} open. Start with Stop 1.</p>")
    elif day and len(stops) == 1:
        out.append(f'<p class="when">Go <strong>{times(stops[0]["status"]["hours"])}</strong>.</p>')
    elif day:
        out.append('<p class="when">These stops aren\'t open at the same time that day, so visit them separately.</p>')
    elif plan["shared_windows"]:
        both = "Both stops" if len(weekly) == 2 else f"All {len(weekly)} stops"
        shared = "; ".join(f"{d} {format_time(s)}–{format_time(e)}" for d, s, e in plan["shared_windows"])
        out.append(f'<p class="when">{both} are open <strong>{shared}</strong> (regular hours). '
                   "Pick a visit day above to check published closures.</p>")
    elif plan["shared_windows"] is not None:
        out.append('<p class="when">No shared opening window. These stops are never open at the same time '
                   "during regular hours, so plan a separate trip for each one.</p>")
    elif weekly and not events:
        out.append('<p class="when">Regular hours are below. Pick a visit day above to check published closures.</p>')
    if not day and events:
        when, _ = next_event(events[0])
        out.append(f'<p class="when">Includes a one-day event on <strong>{day_label(when)}</strong>. '
                   "Pick that day above to plan the trip around it.</p>")
    blocked = sum(len(s["items"]) for s in plan["not_this_day"])
    if blocked:
        out.append(f'<p class="visit-warn" role="note">{count(range(blocked))} can\'t go on {day_label(day)}: a stop is '
                   "closed or doesn't take them that day. See “Not possible” below for the next confirmed date.</p>")
    if plan["check_first"]:
        verb = "needs" if len(plan["check_first"]) == 1 else "need"
        out.append(f'<p class="visit-warn" role="note">{count(plan["check_first"])} {verb} checking first. '
                   "See “Needs checking” below.</p>")
    if any(s.get("status", {}).get("status") == "uncertain" for s in stops):
        out.append('<p class="visit-warn" role="note">Holiday: OneTrip doesn\'t have holiday hours for at least one stop. '
                   "Call or check before you go.</p>")
    checked, days_old = rules_checked(rules)
    meta = f"Rules last checked {checked:%b} {checked.day}, {checked.year}."
    compare = (' <a class="dd-jump" href="#compare">Compare towns</a>'
               if not county_only and other_town(next((g for g, r in RULESETS.items() if r is rules), None)) else "")
    out.append(f'<p class="meta">{meta} <a class="dd-jump" href="#town">Change town</a> '
               f'<a class="dd-jump" href="#day">Change day</a>{compare}</p>')
    if days_old > STALE_AFTER_DAYS:
        out.append(f'<p class="visit-warn" role="note">These rules were checked {days_old} days ago and '
                   "may be out of date. Check the sources before you go.</p>")
    # The sign holds the headline lines ("when" sentences); warnings sit under it in their own color.
    sign = [x for x in out[:notes_from]] + [x for x in out[notes_from:] if 'class="when"' in x]
    rest = [x for x in out[notes_from:] if 'class="when"' not in x]
    return '<header class="trip-head">' + "".join(sign) + "</div>" + "".join(rest) + "</header>"


def format_plan(plan, rules=None):
    rules = rules or RULES
    day = plan["day"]
    out = [summary_block(plan, rules)]
    if plan["stops"]:
        out.append('<div class="stops">' + "".join(
            stop_block(n, stop, day, (n == 1 and len(plan["stops"]) > 1 and day is not None), rules)
            for n, stop in enumerate(plan["stops"], 1)) + "</div>")
    if plan["not_this_day"]:
        entries = []
        for stop in plan["not_this_day"]:
            names = ", ".join(f"<strong>{item_name(e)}</strong>" for e in stop["items"])
            next_day, status = stop["next_open"]
            sure = stop["facility"].get("closures_checked", True)
            nxt = (f"{'Next confirmed date' if sure else 'Next open day under regular hours'}: {day_label(next_day)}, "
                   f"{times(status['hours'])}{'' if sure else ' (holiday closures not checked)'}."
                   if next_day else later_event_note(stop["facility"], day, "No confirmed date found in the next two months."))
            entries.append(f"{names}: {esc(stop['facility']['name'])} ({esc(stop['status']['reason'])}). {nxt}")
        out.append(f'<section class="not-today"><h3>{icon("calendar")}Not possible on {day_label(day)}</h3>'
                   + bullet_list(entries)
                   + '<p class="fix"><a class="dd-jump" href="#day">Pick another day</a></p></section>')
    if plan["check_first"]:
        entries = []
        for e in plan["check_first"]:
            extra = f" {esc(rules['fallback_contact'])}" if e["type"] == "none" else ""
            kind = "" if e["item"] == "not_supported" else f' <span class="kind">({item_kind(e)})</span>'
            fix = (f' <a class="dd-jump" href="#row-{e["row"]}">Change this item</a>' if e.get("row") is not None else "")
            entries.append(f"<strong>{item_name(e)}</strong>{kind}. {esc(e['why'])}{extra}{fix}")
        out.append(f'<section class="check-first"><h3>{icon("alert")}Needs checking before you go</h3>'
                   "<p>OneTrip didn't add these to your trip.</p>" + bullet_list(entries)
                   + source_links([sid for e in plan["check_first"] for sid in e["sources"]], rules["sources"]) + "</section>")
    if plan["home"]:
        out.append(f'<section class="home"><h3>{icon("home")}No trip needed</h3>'
                   + bullet_list(f"<strong>{item_name(e)}</strong> <span class=\"kind\">({item_kind(e)})</span>. {esc(e['why'])}"
                                 for e in plan["home"])
                   + source_links([sid for e in plan["home"] for sid in e["sources"]], rules["sources"]) + "</section>")
    return '<div class="trip">' + "".join(out) + "</div>"


def county_keys(entry):
    """Which county accept-list keys a confirmed item maps to. [] means it isn't a county hazardous-waste item."""
    return cp.keys_for(entry["item"], entry.get("detail"))


def county_item_line(entry, program):
    """What the county's own page says about one confirmed item. Never fills a gap with a guess."""
    full = {**entry, "label": label(entry["item"])}
    name = f'<strong>{item_name(full)}</strong> <span class="kind">({item_kind(full)})</span>'
    keys = county_keys(entry)
    if not keys:
        return f"{name}: not a county hazardous-waste item. Check your town's rules in Recycle Coach."
    names = pl.COUNTY_HHW["accept_keys"]
    said = {k: program["accepts"].get(k) for k in keys}
    notes = [program["accept_notes"][k] for k in keys if k in program["accept_notes"]]
    empty_can = (entry["item"] == "aerosol_can" and (entry.get("detail") or "").startswith("Empty")
                 and not program.get("takes_empty_cans"))  # only when the county's page says empty cans are taken
    if empty_can:
        verdict = '<span class="cty-ask">Empty cans aren\'t covered by the county\'s hazardous-waste list. Ask your town.</span>'
    elif all(v is True for v in said.values()):
        verdict = '<span class="cty-yes">The county lists this as accepted.</span>'
    elif all(v is False for v in said.values()):
        verdict = '<span class="cty-no">The county says not to bring this.</span>'
    elif all(v is None for v in said.values()):
        verdict = '<span class="cty-ask">The county page OneTrip read doesn\'t say. Ask before you go.</span>'
    else:
        parts = [f"{names[k].lower()}: " + {True: "accepted", False: "not accepted", None: "not stated"}[v] for k, v in said.items()]
        verdict = '<span class="cty-ask">It depends on the type (' + "; ".join(parts) + ").</span>"
    return f"{name}: {verdict}" + "".join(f" {esc(n)}" for n in dict.fromkeys(notes))


def county_block(geoid, confirmed):
    """County household hazardous waste program for a town OneTrip hasn't verified. County level only. A confirmed
    county (places.county_confirmed) shows its dates or year-round site; a waiting one (places.county_waiting)
    shows its program with "No upcoming dates posted yet" and no date, time or place. Otherwise ""."""
    program = pl.county_program(geoid)
    now = today()
    if pl.county_waiting(program, now):
        return county_waiting_block(geoid, program, confirmed, now)
    if not pl.county_confirmed(program, now):
        return ""
    county = pl.TOWNS[geoid]["county"]
    coming = [e for e in program["events"] if date.fromisoformat(e["date"]) >= now]
    when = []
    for e in coming:
        day = date.fromisoformat(e["date"])
        label_day = "Today" if day == now else f"{day_label(day)}, {day.year}"
        when.append(f'<strong>{label_day}, {format_time(e["start"])}–{format_time(e["end"])}</strong>: {esc(e["place"])}, '
                    f'{esc(e["address"])}. {link(directions_link(e["address"]), "Directions")}')
    places = []
    for site in program["sites"]:
        line = f'<strong>{esc(site["name"])}</strong>, {esc(site["address"])}.'
        if site.get("hours"):
            line += f' {esc(site["hours"])}'
        if site.get("note"):
            line += f' {esc(site["note"])}'
        places.append(line + f' {link(directions_link(site["address"]), "Directions")}')
    out = [f'<section class="directory county"><h3>{icon("pin")}{esc(county)} hazardous waste drop-off</h3>',
           f'<p class="cty-chip"><span class="chip chip-dir">County level only</span> '
           f'<span class="cty-date">checked {program["sources"][0]["last_checked"]}</span></p>',
           f'<p>Run by {esc(program["run_by"])}. {esc(program["how"])}</p>']
    if when:
        out.append("<h4>Upcoming dates</h4>" + bullet_list(when))
    if "facility" in program["kind"]:  # an events-only county's dated events already say where
        out.append("<h4>Where</h4>" + bullet_list(places))
    if program.get("dates_note"):
        out.append(f'<p class="cty-small">{esc(program["dates_note"])}</p>')
    if confirmed:
        out.append("<h4>Your items</h4>" + bullet_list(county_item_line(c, program) for c in confirmed))
    if program.get("more"):
        out.append(f'<p class="cty-small">{esc(program["more"])}</p>')
    if program["who"]:
        out.append('<details class="fold" open><summary><h4>Who can use it</h4>'
                   f'<span class="fold-n">{len(program["who"])} rule{"" if len(program["who"]) == 1 else "s"}</span></summary>'
                   + bullet_list(esc(w) for w in program["who"]) + "</details>")
    if program.get("phone"):
        out.append(f'<p class="cty-small">Questions: {esc(program["phone"])}</p>')
    sources = {str(i): src for i, src in enumerate(program["sources"])}
    out.append(source_links(sources, sources) + "</section>")
    return "".join(out)


def county_waiting_block(geoid, program, confirmed, now):
    """A county with no upcoming date: what it runs and its rules, from its own page, but nowhere to go yet."""
    county = pl.TOWNS[geoid]["county"]
    out = [f'<section class="directory county waiting"><h3>{icon("pin")}{esc(county)} hazardous waste program</h3>',
           f'<p class="cty-chip"><span class="chip chip-dir">County level only</span> '
           f'<span class="cty-date">checked {program["sources"][0]["last_checked"]}</span></p>',
           f'<p class="cty-wait" role="note"><strong>{esc(pl.no_dates_line(now))}</strong></p>',
           f'<p>Run by {esc(program["run_by"])}. {esc(program["how"])}</p>']
    if program.get("dates_note") and not program["events"]:  # a county whose dates have all passed: its note is stale
        out.append(f'<p class="cty-small">{esc(program["dates_note"])}</p>')
    if confirmed and program["accepts"]:
        out.append("<h4>What its page says about your items</h4>"
                   + bullet_list(county_item_line(c, program) for c in confirmed))
    if program.get("more"):
        out.append(f'<p class="cty-small">{esc(program["more"])}</p>')
    if program["who"]:
        out.append('<details class="fold"><summary><h4>Who can use it</h4>'
                   f'<span class="fold-n">{len(program["who"])} rule{"" if len(program["who"]) == 1 else "s"}</span></summary>'
                   + bullet_list(esc(w) for w in program["who"]) + "</details>")
    if program.get("phone"):
        out.append(f'<p class="cty-small">Questions: {esc(program["phone"])}</p>')
    sources = {str(i): src for i, src in enumerate(program["sources"])}
    out.append(source_links(sources, sources) + "</section>")
    return "".join(out)


def directory_links(geoid):
    """Where to check a town's own rules: NJDEP's Recycle Coach page and the county recycling coordinator."""
    county, info = pl.county_info(geoid)
    links = [f"{link(info['recycle_coach_url'], f'Recycle Coach for {county}')} (NJDEP): your town's recycling "
             "rules and drop-off information.",
             f"County recycling coordinator: {esc(info['coordinator_agency'])} (NJDEP list)."]
    return (f'<section class="directory"><h3>{icon("book")}Where to check your town\'s rules</h3>' + bullet_list(links)
            + source_links(["njdep_recycle_coach", "njdep_coordinators"], pl.STATEWIDE["sources"]) + "</section>")


def format_directory(geoid, confirmed, day=None):
    """Result for a town OneTrip hasn't verified. In a county OneTrip can plan (county_plan.plannable), a
    county-level hazardous waste trip; otherwise the county's hazardous waste program (county level only).
    Then the official directory. Never town stops or town hours."""
    plan, county_rules = cp.build(geoid, RULES, confirmed, day, today())
    if plan is not None:
        trip = format_plan(plan, county_rules)
        return trip[:-len("</div>")] + directory_links(geoid) + "</div>"
    county, info = pl.county_info(geoid)
    links = [f"{link(info['recycle_coach_url'], f'Recycle Coach for {county}')} (NJDEP): your town's recycling "
             "rules and drop-off information.",
             f"County recycling coordinator: {esc(info['coordinator_agency'])} (NJDEP list)."]
    block = county_block(geoid, confirmed)
    program = pl.county_program(geoid)
    waiting = pl.county_waiting(program, today())
    items = "" if block and (not waiting or program["accepts"]) else ('<section class="home"><h3>' + icon("list") + "Your confirmed items</h3>" + bullet_list(
        f"<strong>{item_name({**c, 'label': label(c['item'])})}</strong> "
        f"<span class=\"kind\">({item_kind({**c, 'label': label(c['item'])})})</span>" for c in confirmed) + "</section>")
    return ('<div class="trip"><header class="trip-head"><div class="sign sign-dir"><div class="sign-ctx">'
            f'<p class="trip-where">{icon("pin")}{esc(pl.label(geoid))}</p></div><h2>Directory only</h2>'
            f'<span class="sr-only" data-dd-announce="trip">Directory only for {esc(pl.label(geoid))}.</span></div>'
            '<p class="visit-warn county-only" role="note">OneTrip hasn\'t verified trip planning for this town, so it won\'t '
            "suggest town stops, town hours or a visit day. "
            + ("Below is your county's hazardous waste program from its own page (it hasn't posted upcoming dates yet), "
               "then the official directory for everything else.</p>" if waiting and block else
               "Below is your county's hazardous waste drop-off, confirmed on the county's own page, then the official directory for everything else.</p>"
               if block else "Use the official directory below.</p>")
            + '<p class="meta"><a class="dd-jump" href="#town">Change town</a></p></header>'
            + block
            + f'<section class="directory"><h3>{icon("book")}Where to check your town\'s rules</h3>' + bullet_list(links) + "</section>"
            + items
            + source_links(["njdep_recycle_coach", "njdep_coordinators"], pl.STATEWIDE["sources"]) + "</div>")


def compare_towns(texts, town, day_iso, *values):
    """Same pile of stuff, same answers, same day, under two verified towns' rules, side by side."""
    other = other_town(town)
    confirmed, missing = confirm_items(texts, values)
    if town not in RULESETS or not other or missing or not confirmed:
        return ""
    try:
        day = parse_day(day_iso)
    except ValueError:
        return ""
    cols = []
    for geoid in (town, other):
        rules = RULESETS[geoid]
        plan = rl.build_plan(rules, confirmed, day, today())
        stops = plan["stops"]
        blocked = [e for s in plan["not_this_day"] for e in s["items"]]
        routed = sum(len(s["items"]) for s in stops) + len(plan["home"])
        total = routed + len(plan["check_first"]) + len(blocked)
        names = lambda entries: ", ".join(item_name(e) for e in entries)
        rows = [f'<li class="cmp-go"><span>Stop {n}: {esc(s["facility"]["name"])}</span>{names(s["items"])}</li>'
                for n, s in enumerate(stops, 1)]
        if plan["home"]:
            rows.append(f'<li class="cmp-go"><span>No trip needed</span>{names(plan["home"])}</li>')
        if blocked:
            rows.append(f'<li class="cmp-ask"><span>Not possible that day</span>{names(blocked)}</li>')
        if plan["check_first"]:
            rows.append(f'<li class="cmp-ask"><span>Needs checking</span>{names(plan["check_first"])}</li>')
        now = " cmp-now" if geoid == town else ""
        shown = '<span class="cmp-flag">Shown above</span>' if geoid == town else ""
        cols.append(f'<div class="cmp-col{now}"><p class="cmp-town">{esc(rules["town"]["name"])}{shown}</p>'
                    f'<p class="cmp-big">{len(stops)} stop{"" if len(stops) == 1 else "s"}</p>'
                    f'<p class="cmp-placed"><strong>{routed} of {count(range(total))} placed</strong></p>'
                    f'<ul>{"".join(rows)}</ul></div>')
    when = f"on {day_label(day)}" if day else "on any day (regular hours)"
    return (f'<section class="compare">'
            f'<p class="cmp-lede" data-dd-announce="compare">The same {count(confirmed)} and the same answers, {when}. '
            "Every difference below comes from each town's official rules.</p>"
            f'<div class="cmp-grid">{"".join(cols)}</div></section>')


def trip_extras(plan_now, texts, town, day_iso, values):
    """What sits under a plan: the checklist download and the compare-two-towns controls.
    Returns updates for: download button, compare box, compare button, compare result, switch button."""
    is_trip = bool(plan_now) and 'class="trip"' in plan_now and bool(live_rows(texts))
    download = checklist_file(texts, town, day_iso, *values) if is_trip else gr.update(visible=False, value=None)
    other = other_town(town) if town in RULESETS else None
    can = bool(is_trip and other and not confirm_items(texts, values)[1])
    label_other = pl.town_name(other) if other else ""
    return [download, gr.update(visible=can),
            gr.update(visible=True, value=f"Compare with {label_other}" if can else "Compare"),
            "", gr.update(visible=False, value=f"Show {label_other}'s full plan" if can else "Show the full plan")]


def after_plan(plan_now, texts, town, day_iso, *values):
    return trip_extras(plan_now, texts, town, day_iso, values)


def refresh_all(plan_now, texts, town, day_iso, *values):
    """After a town, day or item change: re-plan a plan that's showing, then refresh what sits under it."""
    new_plan = refresh_plan(plan_now, texts, town, day_iso, *values)
    shown = new_plan if isinstance(new_plan, str) else plan_now
    return [new_plan] + trip_extras(shown, texts, town, day_iso, values)


def after_edit(plan_now, texts, town, day_iso, *values):
    """After any change to the item rows: the review line, then the same refresh as a town or day change."""
    return [review_status(texts, *values)] + refresh_all(plan_now, texts, town, day_iso, *values)


def show_compare(texts, town, day_iso, *values):
    """Outputs: the comparison, the "show the other town's plan" button, and the compare button
    (hidden once its result is on the page; any later change brings it back)."""
    result = compare_towns(texts, town, day_iso, *values)
    return result, gr.update(visible=bool(result)), gr.update(visible=not result)


def switch_town(town):
    """Show the other verified town's full plan: same outputs as picking it in the town box."""
    other = other_town(town)
    return other, town_status(other), gr.update(visible=False, choices=[], value=None), gr.update(value=other)


def plan_text(plan, rules=None):
    """A plain-text checklist of the trip, to save or print."""
    rules = rules or RULES
    checked, _ = rules_checked(rules)
    day = plan["day"]
    out = [f"OneTrip trip checklist: {rules['town']['name']}{' for ' + day_label(day) if day else ''} "
           f"(made {today().isoformat()})",
           f"Rules last checked {checked.isoformat()}. Hours can change: check the sources before you go.", ""]
    if rules.get("scope") == cp.SCOPE:
        out[2:2] = [f"COUNTY LEVEL ONLY: OneTrip hasn't verified {rules['town']['name']}. This covers only the items "
                    f"{rules['town']['county']}'s program lists as accepted at its year-round site. Check everything else "
                    "with your town."]
    if day and plan["day_windows"]:
        start, end = plan["day_windows"][0]
        out += [f"Go between {format_time(start)} and {format_time(end)}, when all stops are open.", ""]
    elif plan["shared_windows"]:
        out += ["Open at the same time (regular hours): "
                + "; ".join(f"{d} {format_time(s)}-{format_time(e)}" for d, s, e in plan["shared_windows"]), ""]
    for n, stop in enumerate(plan["stops"], 1):
        f = stop["facility"]
        out += [f"STOP {n}: {f['name']}"]
        if day:
            out += [f"{day_label(day)}: {times(stop['status']['hours'])} ({stop['status']['reason']})"]
        elif "event_dates" in f:
            when, status = next_event(stop)
            out += [f"One-day event: {day_label(when)}, {times(status['hours'])}"]
        else:
            out += [f"Regular hours: {format_hours(f['regular_hours'])}"]
        for e in stop["items"]:
            out += [f"[ ] {e['text'] or e['label']} ({e['label']}{', ' + e['detail'].lower() if e.get('detail') else ''})"]
            if day is None and e.get("only_dates") and e.get("next_date"):
                when, status = e["next_date"]
                out += [f"    Only on set days. Next: {day_label(when)}, {times(status['hours'])}"]
        out += [f"Before you go: {b}" for b in f["eligibility"] + f["prep"]]
        out += [f"Where: {f['address']}" + (f" ({f['where']})" if f["where"] else "")] + ([f"Phone: {f['phone']}"] if f["phone"] else [])
        out += [f"Note: {note}" for note in f["schedule_notes"]] + [""]
    if plan["not_this_day"]:
        out += [f"NOT POSSIBLE ON {day_label(day).upper()}"]
        for stop in plan["not_this_day"]:
            next_day, status = stop["next_open"]
            sure = stop["facility"].get("closures_checked", True)
            nxt = (f"{'next confirmed date' if sure else 'next open day under regular hours (holiday closures not checked)'} "
                   f"{day_label(next_day)}, {times(status['hours'])}" if next_day else later_event_note(stop["facility"], day, "no date in 2 months", "next")).rstrip(".")
            out += [f"- {', '.join(e['text'] or e['label'] for e in stop['items'])}: {stop['facility']['name']} "
                    f"({stop['status']['reason']}); {nxt}"]
        out += [""]
    if plan["check_first"]:
        out += ["NEEDS CHECKING (not in this trip)"]
        out += [f"- {e['text'] or e['label']}: {e['why']}" for e in plan["check_first"]]
        if rules.get("scope") == cp.SCOPE or any(e["type"] == "none" for e in plan["check_first"]):
            out += [rules["fallback_contact"]]
        out += [""]
    if plan["home"]:
        out += ["NO TRIP NEEDED"] + [f"- {e['text'] or e['label']}: {e['why']}" for e in plan["home"]] + [""]
    out += ["Sources:"] + [f"- {s['title']}: {s['url']}" for s in rules["sources"].values()]
    return "\n".join(out) + "\n"


def checklist_file(texts, town, day_iso, *values):
    """Offer the trip as a downloadable text file once every item is confirmed (verified towns only)."""
    confirmed, missing = confirm_items(texts, values) if live_rows(texts) else ([], ["empty"])
    try:
        day = parse_day(day_iso)
    except ValueError:
        missing = ["past day"]
    if missing:
        return gr.update(visible=False, value=None)
    if town in RULESETS:
        rules = RULESETS[town]
        plan = rl.build_plan(rules, confirmed, day, today())
    else:
        plan, rules = cp.build(town, RULES, confirmed, day, today())
        if plan is None:
            return gr.update(visible=False, value=None)
    path = Path(tempfile.mkdtemp(prefix="onetrip-")) / "onetrip-trip.txt"
    path.write_text(plan_text(plan, rules), encoding="utf-8")
    return gr.update(visible=True, value=str(path))


def refresh_plan(plan_now, texts, town, day_iso, *values):
    """Re-plan after a town or day change, but only if a plan (or its prompt) is already showing."""
    if plan_now and ('class="trip"' in plan_now or "needs-more" in plan_now):
        return make_plan(texts, town, day_iso, *values) if live_rows(texts) else PLAN_PLACEHOLDER
    return gr.update()


def refresh_checklist(plan_now, texts, town, day_iso, *values):
    if live_rows(texts) and plan_now and 'class="trip"' in plan_now:
        return checklist_file(texts, town, day_iso, *values)
    return gr.update(visible=False, value=None)


def about_markdown():
    n_train = len(ml.load_examples(ml.TRAIN_CSV)[0])
    towns = []
    for geoid, rules in RULESETS.items():
        if (geoid in BURLINGTON and geoid != CHESTERFIELD or geoid in OCEAN and geoid != OCEAN[0]
                or geoid in SUSSEX and geoid != SUSSEX[0]):
            continue
        sources = "\n".join(f"- [{s['title']}]({s['url']}), last checked {s['last_checked']}"
                            for s in rules["sources"].values())
        flags = "\n".join(f"- **{f['topic']}:** {f['detail']}" for f in rules["verification_flags"])
        towns.append(f"**{rules['town']['name']}, {rules['town']['county']}: official sources**\n{sources}\n\n"
                     f"**Flagged for verification**\n{flags}")
    burl = []
    for geoid in BURLINGTON:
        if geoid == CHESTERFIELD:
            continue
        rules = RULESETS[geoid]
        own = [s for k, s in rules["sources"].items() if k.endswith("_brochure")]
        flags = [f for f in rules["verification_flags"] if f["source"].endswith("_brochure")]
        line = f"- **{rules['town']['name']}:** " + ", ".join(f"[{s['title']}]({s['url']}), checked {s['last_checked']}" for s in own)
        burl.append(line + "".join(f"\n  - {f['topic']}: {f['detail']}" for f in flags))
    if burl:
        towns.append(f"**The other Burlington County towns: official sources** (each also uses the county sources listed "
                     f"under Chesterfield)\n" + "\n".join(burl))
    ocean = []
    for geoid in OCEAN[1:]:
        rules = RULESETS[geoid]
        own = [s for k, s in rules["sources"].items() if not k.startswith("ocean_")]
        flags = [f for f in rules["verification_flags"] if f["topic"].startswith("How OneTrip")]
        line = f"- **{rules['town']['name']}:** " + (", ".join(f"[{s['title']}]({s['url']}), checked {s['last_checked']}" for s in own)
                                                    or "no town drop-off; county centers only")
        ocean.append(line + "".join(f"\n  - {f['detail']}" for f in flags))
    if ocean:
        towns.append(f"**The other Ocean County towns: official sources** (each also uses the county sources listed under "
                     f"{RULESETS[OCEAN[0]]['town']['name']})\n" + "\n".join(ocean))
    sussex = []
    for geoid in SUSSEX[1:]:
        rules = RULESETS[geoid]
        own = [s for k, s in rules["sources"].items() if not k.startswith("scmua_")]
        flags = [f for f in rules["verification_flags"] if f["topic"].startswith("How OneTrip")]
        line = f"- **{rules['town']['name']}:** " + (", ".join(f"[{s['title']}]({s['url']}), checked {s['last_checked']}" for s in own)
                                                    or "no town page found; SCMUA only")
        sussex.append(line + "".join(f"\n  - {f['detail']}" for f in flags))
    if sussex:
        towns.append(f"**The other Sussex County towns: official sources** (each also uses the SCMUA sources listed under "
                     f"{RULESETS[SUSSEX[0]]['town']['name']})\n" + "\n".join(sussex))
    town_text = "\n\n".join(towns)
    unverified = {row["county"] for g, row in pl.TOWNS.items() if g not in RULESETS}  # counties not fully verified
    shown = [name for name, c in pl.COUNTY_HHW["counties"].items() if pl.county_confirmed(c, today()) and name in unverified]
    planned = planned_counties()
    planned_text = (f"In the other towns of {join_and(planned)}, it plans county-level drop-off trips: only the items the "
                    "county program's own page lists as accepted at its year-round site, with its published hours, marked "
                    '"County level only". Those towns\' own rules aren\'t verified.\n' if planned else "")
    info_only = [n for n in shown if n not in planned]
    county_text = (f'For towns in {join_and(info_only)}, it also shows the county\'s hazardous waste drop-off, marked '
                   '"County level only". A county is shown only when its official page gave the accepted items and a '
                   "place with a time that is still ahead.\n" if info_only else "")
    waiting = [n for n, c in pl.COUNTY_HHW["counties"].items() if pl.county_waiting(c, today())]
    county_text += (f"In the other {len(waiting)} counties ({', '.join(waiting)}), it shows the county's hazardous waste "
                    "program and rules from its own page, with \"No upcoming dates posted yet\" and no date, time or place "
                    "until the county posts one. All 21 counties were last read on "
                    f"{pl.COUNTY_HHW['dates_rechecked']['on']}. {pl.COUNTY_HHW['dates_rechecked']['note'].split('. ', 1)[1]}\n"
                    if waiting else "")
    photo_text = ("Photo suggestions are off, so a photo only adds a row that you label yourself. Photos are read on "
                  "this computer and deleted right away." if PHOTO_MODEL is None else
                  "A photo suggests one of seven kinds of item (laptop, plastic bags, cardboard or paper, paint, battery, "
                  "spray can, clothes or shoes) for you to confirm. It uses a pretrained image network (MobileNetV3 "
                  "Small) with a scikit-learn logistic regression trained on 9,168 reviewed photos from open datasets. "
                  "It got 92.4% of 1,833 held-out photos right, but those came from the same datasets, so that number "
                  "is optimistic. **It hasn't been tested on phone photos yet**, which is why it only suggests: you "
                  "confirm every item, a spray can is never pre-filled, and the town's rules still decide the trip. "
                  "Photos are read on this computer and deleted right away.")
    extra = sum(len(ml.load_examples(ml.ROOT / e["path"])[0]) for e in CONFIG["settings"].get("extra_training", []))
    built = ("TF-IDF word features plus small pretrained word embeddings, with logistic regression, trained on "
             f"{n_train} starter phrases written for this project and {extra:,} item names from Toronto's public "
             "Waste Wizard list") if extra else (
             f"TF-IDF features + logistic regression, trained on {n_train} synthetic starter phrases written for this project")
    return f"""
**How it works.** A small machine-learning model ({built}) suggests what each line is. You confirm or
correct every suggestion. Only then does OneTrip look up the official rule for that item in your town. The
model never decides where anything goes.

**When OneTrip asks instead of guessing.** It leaves the answer blank and shows one-tap choices when
the model's top score is below {POLICY['min_score']}, when its top two guesses are look-alike items that score
close together (like paper vs. plastic bags, or a battery vs. the device it came out of), when one line
names several items, when a spray can doesn't say what's inside, and always for words that could mean two
things ("bags", "sacks", "notebook", "oil"). These cutoffs were chosen on validation data, not test data.
Paint and batteries always get a follow-up question, because the type changes where they go.
The model score ranks the model's guesses. It is not the chance that the guess is right.

**Where OneTrip plans trips.** Verified towns: {verified_towns_text()}.
{planned_text}For every other New Jersey town it shows the official directory instead: NJDEP's Recycle Coach page and
county recycling coordinator ([NJDEP list]({pl.STATEWIDE["sources"]["njdep_coordinators"]["url"]})).
{county_text}Town and ZIP lookup uses Census 2020 data; Census ZIP areas approximate USPS ZIP codes.

{town_text}

**Photos.** {photo_text}

{"**Data credit.** Contains information licensed under the Open Government Licence – Toronto (Waste Wizard item names, used to train the item model)." + chr(10) + chr(10) if extra else ""}**Privacy.** OneTrip never asks for your home address, only a town or ZIP code. It only shows public facility addresses.
"""


# ---------- look: warm paper, light big type, one deep-teal sign for verified routes ----------
# Reference: &why's GWH Impact Report case (why.de/cases/gwh-impact-report): cream paper, near-black text,
# large light headlines with tight tracking, pill buttons with a lime primary, full-width black bands, and a
# block mosaic in GWH's teal / lime / peach / pink. The mosaic here is plain CSS squares, not their artwork.
# Meaning never rides on colour alone: solid deep-teal sign = a verified route; pale mint outlined sign =
# information only (directory, county level); peach = check first. The words always say it too.

THEME = gr.themes.Base(
    primary_hue="lime",
    neutral_hue="stone",
    font=[gr.themes.GoogleFont("Atkinson Hyperlegible Next", weights=(300, 400, 600, 700)), "system-ui", "sans-serif"],
).set(
    body_background_fill="#FBF7F0",          # cream paper (the reference's page colour)
    body_background_fill_dark="#121212",
    background_fill_primary="#FFFFFF",
    background_fill_primary_dark="#1C1C1C",
    background_fill_secondary="#FFFFFF",
    background_fill_secondary_dark="#1C1C1C",
    block_background_fill="transparent",
    block_background_fill_dark="transparent",
    block_border_width="0px",
    block_padding="0px",
    block_border_color="#E7E0D5",
    block_border_color_dark="#2A2724",
    border_color_primary="#E7E0D5",
    border_color_primary_dark="#2A2724",
    body_text_color="#141414",               # 17.3:1 on the paper
    body_text_color_dark="#F3EFE8",          # 16.4:1
    body_text_color_subdued="#5C5650",       # 6.8:1
    body_text_color_subdued_dark="#B8B0A6",  # 8.7:1
    block_label_text_color="#141414",
    block_label_text_color_dark="#F3EFE8",
    block_title_text_color="#141414",
    block_title_text_color_dark="#F3EFE8",
    block_title_text_weight="600",
    block_title_text_size="1rem",
    block_info_text_size="0.95rem",
    input_background_fill="#FFFFFF",
    input_background_fill_dark="#1C1C1C",
    input_border_width="1px",
    input_border_color="#857D74",            # 4.1:1 against the input fill
    input_border_color_dark="#7D766E",       # 3.8:1
    input_border_color_hover="#141414",
    input_border_color_hover_dark="#F3EFE8",
    input_border_color_focus="#141414",
    input_border_color_focus_dark="#DDF781",
    input_radius="14px",
    input_text_size="1.05rem",
    input_placeholder_color="#5C5650",       # 7.2:1 on white
    input_placeholder_color_dark="#B8B0A6",
    color_accent="#0B4A46",
    color_accent_soft="#DDF2EE",
    color_accent_soft_dark="#10302D",
    checkbox_border_color="#857D74",         # unchecked radios and boxes need a 3:1 edge
    checkbox_border_color_dark="#7D766E",
    checkbox_background_color_selected="#0B4A46",
    checkbox_background_color_selected_dark="#3CBFB5",
    checkbox_border_color_selected="#0B4A46",
    checkbox_border_color_selected_dark="#3CBFB5",
    checkbox_label_background_fill="#FFFFFF",
    checkbox_label_background_fill_dark="#1C1C1C",
    checkbox_label_border_color="#857D74",
    checkbox_label_border_color_dark="#7D766E",
    button_primary_background_fill="#DDF781",          # lime pill, black text 15.5:1
    button_primary_background_fill_dark="#DDF781",
    button_primary_background_fill_hover="#CDEB5E",
    button_primary_background_fill_hover_dark="#E8FBA6",
    button_primary_border_color="#141414",             # lime has no edge on cream (1.1:1), so the pill is outlined
    button_primary_border_color_dark="#DDF781",
    button_primary_text_color="#141414",
    button_primary_text_color_dark="#141414",
    button_secondary_background_fill="#FFFFFF",
    button_secondary_background_fill_dark="#1C1C1C",
    button_secondary_background_fill_hover="#F3EEE6",
    button_secondary_background_fill_hover_dark="#2A2724",
    button_secondary_border_color="#141414",
    button_secondary_border_color_dark="#B8B0A6",
    button_secondary_text_color="#141414",
    button_secondary_text_color_dark="#F3EFE8",
    button_large_radius="999px",
    button_large_text_weight="600",
    button_large_text_size="1.05rem",
    button_small_radius="999px",
    button_small_text_weight="600",
    button_small_text_size="0.95rem",
    button_small_padding="0.55rem 1.1rem",
    link_text_color="#0B6B64",               # 6.0:1
    link_text_color_dark="#8EDDD4",          # 12.0:1
    link_text_color_hover="#0B4A46",
    link_text_color_hover_dark="#BFE9E3",
    button_border_width="1.5px",
    block_radius="16px",
    block_shadow="none",
    block_shadow_dark="none",
    layout_gap="14px",
)

# Atkinson Hyperlegible Next (Braille Institute) carries everything: drawn so similar letters stay distinct. Its
# light weight gives the reference's large, thin headlines; body text stays at the regular weight.
# Open in light mode unless the address asks for a theme (?__theme=dark still works, and the browser checks use it).
# Gradio reads ?__theme= when it starts, before this script could change it, so a missing value means one quick
# reload with ?__theme=light. The CSS rule "body:not(.dark)" below covers Gradio's own dark page background.
LIGHT_FIRST = ("<script>(function(){var u=new URL(window.location.href);"
               "if(!u.searchParams.has('__theme')){u.searchParams.set('__theme','light');"
               "window.location.replace(u.toString());}})();</script>")
HEAD = (LIGHT_FIRST + '<link rel="preconnect" href="https://fonts.googleapis.com">'
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
        '<link href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible+Next:wght@300;400;600;700&display=swap" rel="stylesheet">')

CSS = """
/* Light mode stays light on a computer set to dark: Gradio's page style paints the body from the system setting. */
html:not(.dark) body:not(.dark) { background: var(--body-background-fill) !important; color: var(--body-text-color) !important; }
/* Tokens. Light: cream paper, near-black ink. Ratios are on the paper unless noted. */
:root { --dd-paper: #FBF7F0; --dd-surface: #FFFFFF; --dd-ink: #141414; --dd-muted: #5C5650;     /* 17.3, 6.8 */
        --dd-line: #857D74; --dd-border: #E7E0D5;                                               /* 4.1 control edge on white; hairline */
        --dd-sign: #0B4A46; --dd-sign-soft: #BFE9E3;                                            /* white 10.1; mint 7.7 on it */
        --dd-accent: #0B4A46; --dd-accent-hover: #083A37; --dd-lime: #DDF781; --dd-band: #000000;
        --dd-ok-text: #0B6B64; --dd-ok-soft: #EEF8C8;                                           /* 6.0 */
        --dd-svc: #0E8A81; --dd-svc-text: #0B5C56; --dd-svc-soft: #DDF2EE;                      /* 4.0 edge; 6.7 on soft */
        --dd-amber-bg: #FCE5D6; --dd-amber-text: #7A3410; --dd-amber-border: #C2612B;           /* 7.4; edge 3.9 */
        --dd-off-bg: #EFEAE2; --dd-off-text: #3D3833; --dd-route: #CFC6B8; --dd-focus: #0B4A46;
        --dd-t1: #0B4A46; --dd-t2: #2BB7AE; --dd-t3: #C9E85A; --dd-t4: #F7B497; --dd-t5: #F6DEDA; --dd-t6: #FFFFFF;
        --dd-reflect: rgba(255, 255, 255, .9); --dd-ease: cubic-bezier(.2, .7, .2, 1);
        --dd-display: "Atkinson Hyperlegible Next", system-ui, sans-serif; }
.dark { --dd-paper: #121212; --dd-surface: #1C1C1C; --dd-ink: #F3EFE8; --dd-muted: #B8B0A6;     /* 16.4, 8.7 */
        --dd-line: #7D766E; --dd-border: #2A2724;                                               /* 3.8 on surface */
        --dd-sign: #0B4A46; --dd-sign-soft: #BFE9E3;                                            /* white 10.1; its edge is the white ring */
        --dd-accent: #3CBFB5; --dd-accent-hover: #5ACDC4; --dd-band: #000000;
        --dd-ok-text: #8EDDD4; --dd-ok-soft: #1F2A12;                                           /* 12.0 */
        --dd-svc: #3CBFB5; --dd-svc-text: #BFE9E3; --dd-svc-soft: #10302D;                      /* 8.3 edge; 10.8 */
        --dd-amber-bg: #3A2217; --dd-amber-text: #F7C3A3; --dd-amber-border: #D9814F;           /* 9.4; edge 6.4 */
        --dd-off-bg: #2A2622; --dd-off-text: #E6E0D8; --dd-route: #3A3632; --dd-focus: #DDF781; }
.gradio-container { max-width: 860px !important; margin: 0 auto !important; padding: 0 0 0 !important; }
/* The bands paint past the column; Gradio clips its container, so let them through (shadows never widen the page). */
.gradio-container { overflow: visible !important; }
html, body { overflow-x: clip; }
.gradio-container .main { padding: 1rem clamp(1rem, 4vw, 1.5rem) 0 !important; }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
.ic { width: 1.15em; height: 1.15em; flex: none; vertical-align: -.2em; color: inherit !important; }
/* Full-width bands without sideways scroll: paint past the column with a shadow, clip it to the viewport. */
.band { position: relative; background: var(--dd-band); color: #FBF7F0; box-shadow: 0 0 0 100vmax var(--dd-band);
        clip-path: inset(0 -100vmax); }

/* Masthead: a pill bar, the promise in large light type, and a block mosaic. */
.mast { padding: .75rem 0 0; }
.mast-bar { display: flex; align-items: center; justify-content: space-between; gap: .75rem; flex-wrap: wrap; }
.mast-pill { display: inline-flex; align-items: center; gap: .25rem; padding: .3rem .4rem .3rem .3rem; border-radius: 999px;
             background: #262626; color: #FBF7F0; }
.mast-brand { display: inline-flex; align-items: center; gap: .45rem; margin: 0; padding: .35rem .9rem .35rem .4rem; border-radius: 999px;
              background: #4A4A4A; font: 700 1.05rem/1 var(--dd-display); color: #fff; }
.mast-brand svg { width: 26px; height: 26px; flex: none; }
.mast-pill a { color: #FBF7F0 !important; text-decoration: none; font-size: .95rem; padding: .55rem .75rem; border-radius: 999px; }
.mast-pill a:hover { background: #3A3A3A; }
.mast-eyebrow, .eyebrow { margin: 0; font: 600 .8rem/1.2 var(--dd-display); letter-spacing: .06em; text-transform: uppercase; color: var(--dd-muted); }
.mast-eyebrow { margin-top: 2.6rem; }
.mast h1 { font-family: var(--dd-display); font-weight: 300; font-size: clamp(2.5rem, 7.4vw, 4rem); line-height: 1.06;
           letter-spacing: -.035em; margin: .6rem 0 0; max-width: 15ch; text-wrap: balance; }
.mast-lede { margin: 1.1rem 0 0 auto; max-width: 34rem; font-size: 1.1rem; line-height: 1.55; color: var(--dd-ink); }
.mast-cov { margin: 1.3rem 0 0 auto; max-width: 34rem; color: var(--dd-muted); font-size: .97rem; line-height: 1.55; }
/* The mosaic: decorative squares in the reference's block colours. It carries no information. */
.mosaic { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: 4px; margin: 2rem 0 0; }
.mosaic i { aspect-ratio: 1; border-radius: 4px; background: var(--c);
            box-shadow: inset 0 -5px 0 rgba(0, 0, 0, .12), inset 0 2px 0 rgba(255, 255, 255, .35); }
.mosaic i:nth-child(n+25) { display: none; }
/* The hook: a full-width black band, like the reference's "From start to finish." section. */
.hook { margin: 3rem 0 0; padding: 3rem 0 2.6rem; }
.hook .eyebrow { color: #B8B0A6; }
.hook-line { display: flex; align-items: center; gap: .6rem; margin: .7rem 0 0; font: 300 clamp(1.9rem, 5.4vw, 3rem)/1.1 var(--dd-display);
             letter-spacing: -.03em; color: #FBF7F0; text-wrap: balance; }
.hook-towns { display: grid; grid-template-columns: 1fr 1fr; gap: .6rem; margin-top: 1.6rem; }
.hook-towns p { display: flex; align-items: center; gap: .5rem; margin: 0; padding: .95rem 1.1rem; border-radius: 14px;
                font: 600 1.05rem/1.25 var(--dd-display); text-wrap: balance; color: #141414; background: var(--dd-lime); }
.hook-towns p:first-child { background: #2BB7AE; }
.hook-towns p + p { justify-content: flex-end; text-align: right; }
.hook-towns .ic { width: 1.3em; height: 1.3em; stroke: #141414; stroke-width: 2.4; }
/* The compare header reuses the hook as a rounded black card inside the column. */
.hook-sm { margin: 0 0 .4rem; padding: 1.4rem 1.4rem 1.3rem; border-radius: 18px; background: var(--dd-band); color: #FBF7F0; }
.hook-sm .hook-line { margin: 0; font-size: clamp(1.6rem, 4.6vw, 2.2rem); }
.hook-sm .hook-line .ic { stroke: var(--dd-lime); }
/* How it works: three tiles in the mosaic colours. */
.how { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .6rem; list-style: none; margin: 2.4rem 0 0; padding: 0; }
.how li { display: flex; flex-direction: column; gap: 1.6rem; margin: 0; padding: 1rem 1.1rem 1.1rem; min-height: 8.5rem;
          font-size: 1.02rem; line-height: 1.35; font-weight: 600; color: #141414; border-radius: 16px; background: #F6DEDA; }
.how li:nth-child(2) { background: #EEF8C8; }
.how li:nth-child(3) { background: #FCE5D6; }
.how li span { font: 300 2.4rem/1 var(--dd-display); letter-spacing: -.03em; }
/* Keyboard users can jump past the header; the link appears only when focused. */
.skip { position: absolute; left: 1rem; top: -4rem; z-index: 10; padding: .7rem 1.2rem; border-radius: 999px; background: var(--dd-lime);
        color: #141414 !important; font-weight: 700; text-decoration: none; box-shadow: inset 0 0 0 1.5px #141414; }
.skip:focus { top: .75rem; }

/* The four steps: lots of room, an eyebrow with a mosaic square, and a large light heading. */
.step { margin-top: 4rem; padding-top: 0; border-top: 0; }
.step-h { display: block; }
.step-h .eyebrow { display: flex; align-items: center; gap: .5rem; }
.step-n { display: inline-block; width: .8rem; height: .8rem; border-radius: 3px; background: var(--c, var(--dd-t1)); }
.step-h h2 { font-family: var(--dd-display); font-weight: 300; font-size: clamp(1.9rem, 5vw, 2.6rem); line-height: 1.1;
             letter-spacing: -.03em; margin: .55rem 0 0; text-wrap: balance; }
.step-sub { margin: .6rem 0 0; color: var(--dd-muted); font-size: 1.02rem; }
/* Gradio wraps neighbouring fields in a tinted "form" box and clips each block; neither suits a plain form. */
.form { background: transparent !important; border: 0 !important; box-shadow: none !important; gap: 14px !important; overflow: visible !important; }
.step .block { overflow: visible !important; }
.step .info-text { margin: .1rem 0 .45rem; }
/* Message slots take no room until they hold a message. */
#items-error:not(:has(.field-error)), #review-line:not(:has(.review)), #compare-result:not(:has(.compare)),
#notice:not(:has(p)) { display: none !important; }
/* Gradio draws list boxes with a fainter edge than text boxes; use the same 3:1 edge on both. */
.step .wrap:has(> .wrap-inner) { border-color: var(--input-border-color) !important; }
.secondary-actions { gap: .6rem !important; }
.secondary-actions button { min-height: 48px; }
.secondary-actions button:first-child { border: 1.5px solid var(--dd-ink) !important; color: var(--dd-ink) !important; }
.secondary-actions button:last-child { border: 0 !important; background: transparent !important; text-decoration: underline;
                                       text-underline-offset: 3px; min-height: 44px; }
button, summary, .tick, label { cursor: pointer; }
button.primary { min-height: 54px; padding-left: 1.6rem !important; padding-right: 1.4rem !important; }
/* The reference's call to action: a lime pill with a diagonal arrow. */
button.primary:not(.dd-busy)::after { content: ""; width: 1em; height: 1em; margin-left: .5em; flex: none; background: currentColor;
  -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M7 17 17 7M8 7h9v9'/%3E%3C/svg%3E") center / contain no-repeat; mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M7 17 17 7M8 7h9v9'/%3E%3C/svg%3E") center / contain no-repeat; }
#town input { font-weight: 600; }
/* The list arrow sits on top of the text box's right end: keep long town names clear of it. */
.step .wrap-inner input { padding-right: 1.75rem !important; text-overflow: ellipsis; }

/* Coverage and readiness notes: a labelled chip, then one plain sentence. */
.cov { display: flex; flex-wrap: wrap; align-items: baseline; gap: .35rem .6rem; }
.cov p { margin: 0; flex: 1 1 16rem; color: var(--dd-muted); font-size: .97rem; }
.cov p strong { color: var(--dd-ink); }
.chip { display: inline-flex; align-items: center; gap: .3rem; font-weight: 700; font-size: .86rem; line-height: 1.2;
        padding: .22rem .65rem .22rem .45rem; border-radius: 999px; border: 1px solid transparent; white-space: nowrap; }
.chip .ic { vertical-align: 0; }
.chip-ok { background: var(--dd-sign); color: #fff; border-color: var(--dd-sign); }
.chip { padding: .28rem .75rem .28rem .5rem; }
.dark .chip-ok { box-shadow: inset 0 0 0 1px var(--dd-reflect); }
.chip-dir { background: var(--dd-svc-soft); color: var(--dd-svc-text); border-color: var(--dd-svc); }
.chip-off { background: var(--dd-off-bg); color: var(--dd-off-text); border-color: var(--dd-line); }
.chip-ask { background: var(--dd-amber-bg); color: var(--dd-amber-text); border-color: var(--dd-amber-border); }
#photo-path, #about { border: 0 !important; border-top: 1px solid var(--dd-border) !important; border-radius: 0 !important;
                       background: transparent !important; padding: 0 .15rem !important; overflow: visible !important; }
#photo-path .label-wrap:focus-visible, #about .label-wrap:focus-visible { outline-offset: -3px !important; }
#about > div:last-child { padding-bottom: 1rem; }
#about h3, #about h4 { font-family: var(--dd-display); font-weight: 700; font-size: 1.125rem; }
#photo-path [data-testid="block-label"] { box-shadow: none !important; background: transparent !important; border: 0 !important; }
#photo-path .label-wrap .icon, #about .label-wrap .icon { display: none !important; }
#photo-path .label-wrap::after, #about .label-wrap::after { content: ""; flex: none; margin: 0 .45rem 0 auto; width: .55rem; height: .55rem;
  border-right: 2px solid var(--dd-muted); border-bottom: 2px solid var(--dd-muted); transform: translateY(-25%) rotate(45deg);
  transition: transform 160ms ease-out; }
#photo-path .label-wrap.open::after, #about .label-wrap.open::after { transform: translateY(15%) rotate(225deg); }
#photo-path .label-wrap, #about .label-wrap { min-height: 48px; align-items: center; font-weight: 600; font-size: 1rem; }
#about { margin-top: 4rem; border-bottom: 0 !important; }
#photo-path .label-wrap span, #about .label-wrap span { text-align: left; }
footer { display: none !important; }  /* Gradio's own footer; OneTrip's is below */
.foot { margin: 3rem 0 0; padding: 2.4rem max(0px, calc(100% - 62ch)) 3rem 0; color: #B8B0A6; font-size: .95rem; line-height: 1.6; }
.foot strong { display: block; margin-bottom: .5rem; color: #FBF7F0; font: 300 1.6rem/1.2 var(--dd-display); letter-spacing: -.02em; }
.step-h, #plan .sign { scroll-margin-top: 1rem; }
.step-h h2:focus, #plan .sign h2:focus { outline: none; }  /* focused by script after it appears; not a control */
#photo-ready { padding: .2rem 0 .5rem; }
.phone-card { display: flex; flex-wrap: wrap; align-items: center; gap: 1rem 1.25rem; margin-top: .75rem;
  padding: 1rem; border: 1.5px solid var(--dd-line); border-radius: 16px; }
.phone-qr { flex: none; line-height: 0; border-radius: 8px; overflow: hidden; }
.phone-qr svg { display: block; width: 200px; height: 200px; }
.phone-card > div:last-child { flex: 1 1 14rem; }
.phone-card p { margin: 0 0 .4rem; color: var(--dd-muted); font-size: .97rem; }
.phone-card .phone-h { display: flex; align-items: center; gap: .4rem; color: var(--dd-ink); font-weight: 700; font-size: 1.05rem; }
.phone-url span { color: var(--dd-ink); word-break: break-all; font-family: ui-monospace, Menlo, monospace; font-size: .85rem; }
#phone-link:not(.open) { display: none !important; }
.phone-card .phone-h:first-child { margin-top: 0; }
.phone-mast { padding: 1.2rem 0 .4rem; }
.phone-mast h1 { margin: .6rem 0 0; font: 300 2rem/1.15 var(--dd-display); letter-spacing: -.02em; }
#phone-msg p, .phone-note { margin: 0 0 .5rem; font-size: 1rem; }
.phone-ok { color: var(--dd-ink); font-weight: 700; }
.phone-note { color: var(--dd-muted); margin-top: .75rem; }
#photo-path { margin-top: 1.25rem; padding-top: 1.1rem !important; gap: .5rem !important; }
.photo-h { margin: 0; font: 700 1.125rem/1.3 var(--dd-display); color: var(--dd-ink); }
.photo-h span { font-weight: 400; color: var(--dd-muted); }
.trip-where { margin: 0; }

/* Step 3: one row per item, with its status beside it. The left edge shows the state. */
.field-error { display: flex; gap: .5rem; align-items: flex-start; margin: 0; padding: .55rem .75rem; border-radius: 6px;
               background: var(--dd-amber-bg); color: var(--dd-amber-text); border-left: 4px solid var(--dd-amber-border); }
.field-error .ic { margin-top: .15em; }
.review { display: flex; gap: .5rem; align-items: flex-start; margin: 0; padding: .6rem .8rem; border-radius: 6px; font-size: 1rem; }
.review .ic { margin-top: .15em; }
.review-ok { background: var(--dd-ok-soft); color: var(--dd-ink); }
.review-ok .ic { color: var(--dd-ok-text); }
.review-ask { background: var(--dd-amber-bg); color: var(--dd-amber-text); }
#notice p { margin: 0; color: var(--dd-muted); }
.item-row { border: 0 !important; border-top: 1px solid var(--dd-border) !important; border-left: 0 !important;
            border-radius: 0 !important; background: transparent !important; animation: none; }
.item-row .item-row, .item-row .styler { border: 0 !important; background: transparent !important; animation: none; }
.item-row:has(.tag-ask) { border-left: 4px solid var(--dd-amber-border) !important; background: var(--dd-amber-bg) !important; }
.item-row:has(.tag-off) { border-left: 4px solid var(--dd-line) !important; }
.item-row:has(.tag-ask) .block:not(.item-hint), .item-row:has(.tag-off) .block:not(.item-hint) { padding-left: .8rem !important; padding-right: .8rem !important; }
.item-row:has(.tag-ask) .item-hint .html-container, .item-row:has(.tag-off) .item-hint .html-container { padding-left: .8rem !important; padding-right: .8rem !important; }
.item-row .item-row:has(.tag-ask), .item-row .item-row:has(.tag-off) { background: transparent !important; border-left: 0 !important; }
.item-row .block, .item-row .styler { overflow: visible !important; }
.item-row .block { background: transparent !important; }
.item-row .block:not(.item-hint) { padding: .3rem 0 .55rem !important; }
.block.item-hint, .prose.item-hint { padding: 0 !important; }
.item-hint .html-container { padding: 1rem 0 .3rem !important; }
#plan .html-container { padding: 0 !important; }
.item-head { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: .3rem .75rem; }
.item-name { font-weight: 700; font-size: 1.08rem; margin: 0; overflow-wrap: anywhere; }
.item-note { margin: .3rem 0 0; color: var(--dd-muted); }
.tag { display: inline-block; font-size: .84rem; font-weight: 700; padding: .14rem .6rem; border-radius: 999px;
       border: 1px solid transparent; white-space: nowrap; }
.status-ok { font-size: .9rem; font-weight: 700; color: var(--dd-ok-text); white-space: nowrap; }
.tag-ask { background: var(--dd-surface); color: var(--dd-amber-text); border-color: var(--dd-amber-border); }
.tag-off { background: var(--dd-off-bg); color: var(--dd-off-text); }
button.row-remove { align-self: flex-end; width: auto !important; min-width: 0 !important; flex: none !important;
                    min-height: 44px; margin: 0 .35rem .2rem 0; padding: .4rem .7rem !important; border: 0 !important;
                    background: transparent !important; color: var(--dd-muted) !important; font-weight: 600;
                    text-decoration: underline; text-underline-offset: 3px; }
button.row-remove:hover { color: var(--dd-ink) !important; }
.add-row { align-items: flex-end !important; gap: .6rem !important; }
.add-row button { min-height: 46px; }

/* One-tap choices: the radio options look and act like large buttons */
.quick-pick .wrap { gap: .5rem !important; }
.quick-pick label { border: 1.5px solid var(--dd-ink) !important; border-radius: 999px !important; gap: 0 !important;
                    background: var(--dd-surface) !important; min-height: 44px; padding: .45rem 1rem !important;
                    font-weight: 600; cursor: pointer; }
.quick-pick label:has(input:checked), .quick-pick label.selected { background: var(--dd-ink) !important; color: var(--dd-paper) !important; }
.quick-pick label:has(input:checked) span, .quick-pick label.selected span { color: var(--dd-paper) !important; }
.quick-pick label:has(input:focus-visible) { outline: 3px solid var(--dd-focus); outline-offset: 2px; }
/* Choice confirmed: the fill and edge ease for 120 ms. Gradio's own 0.2 s "all" transition turned the
   text white before the fill arrived and delayed the focus outline. The text color switches in one step
   at the point where the fill keeps it readable (about 60 ms in when selecting, 20 ms when clearing),
   so it never fades through a low-contrast midpoint. Focus stays instant. */
.quick-pick label, .quick-pick label span {
  transition: background-color 120ms ease-out, border-color 120ms ease-out, color 20ms steps(1, end) !important; }
.quick-pick label:has(input:checked), .quick-pick label:has(input:checked) span {
  transition: background-color 120ms ease-out, border-color 120ms ease-out, color 60ms steps(1, end) !important; }
.quick-pick input { position: absolute; opacity: 0; width: 0; height: 0; margin: 0; }
/* The follow-up question (paint type, battery type): plain radio rows with a clear selected state. */
.detail-q label { border-radius: 12px !important; min-height: 44px; }
.detail-q label:has(input:checked) { border-color: var(--dd-accent) !important; background: var(--dd-ok-soft) !important;
                                     box-shadow: inset 0 0 0 1px var(--dd-accent); }

/* Step 4: the trip. A green guide sign on top says where, when and how much is placed. */
.trip { background: transparent; border: 0; padding: 0; }
.sign { background: var(--dd-sign); color: #fff; border-radius: 20px; padding: 1.5rem 1.6rem 1.6rem; }
.dark .sign:not(.sign-svc):not(.sign-dir) { box-shadow: inset 0 0 0 1.5px var(--dd-reflect); }
/* Information-only results use the blue "services" sign, and say so in words too. */
.sign-svc, .sign-dir { background: var(--dd-svc-soft); color: var(--dd-ink); box-shadow: inset 0 0 0 2px var(--dd-svc); }
#plan .sign-svc h2, #plan .sign-dir h2, .sign-svc .when, .sign-svc .coverage, .sign-svc .when strong, .sign-svc .coverage strong { color: var(--dd-ink); }
.sign-svc .trip-where, .sign-svc .trip-day, .sign-dir .trip-where { color: var(--dd-svc-text) !important; }
.sign-svc .meter i { background: var(--dd-svc); }
.sign-svc, .sign-dir { border-radius: 20px; }
.sign-svc .meter i.off { background: transparent; box-shadow: inset 0 0 0 1.5px var(--dd-svc); }
.sign-ctx { display: flex; flex-wrap: wrap; gap: .2rem 1.1rem; }
.sign-ctx p { text-wrap: balance; }
.sign .trip-where, .sign .trip-day { display: flex; align-items: center; gap: .35rem; margin: 0; font-size: .95rem;
                                     font-weight: 700; color: var(--dd-sign-soft); }
#plan .sign h2 { font-family: var(--dd-display); font-weight: 300; font-size: clamp(2.2rem, 7.6vw, 3.3rem); line-height: 1.05; text-wrap: balance;
                 letter-spacing: -.035em; margin: .8rem 0 .6rem; color: #fff; }
.sign .when, .sign .coverage { font-size: 1.05rem; margin: .3rem 0 0; color: #fff; }
.sign .when strong, .sign .coverage strong { color: #fff; }
.meter { display: inline-flex; gap: 3px; margin-right: .55rem; vertical-align: .08em; }
.meter i { width: 14px; height: 14px; border-radius: 3px; background: var(--dd-lime); }
.meter i.off { background: transparent; box-shadow: inset 0 0 0 1.5px rgba(255, 255, 255, .8); }

.trip-head .visit-warn { margin: .6rem 0 0; }
#plan .trip-head .meta { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 1.1rem; margin: .55rem .15rem 0; }
.meta, .muted, .sources, .visit-label, .why, .kind, .schedule-notes, .fold-n { color: var(--dd-muted); }
.meta { font-size: .9rem; }
a.dd-jump { display: inline-block; padding: .3rem 0; font-weight: 700; white-space: nowrap; }
#plan li a.dd-jump { display: inline; padding: 0; }  /* inside a sentence: keep the line spacing even */
.placeholder { margin: 0; padding: 1.3rem; text-align: center; color: var(--dd-muted);
               border: 1.5px dashed var(--dd-line); border-radius: 16px; }
#plan p { display: block; }  /* Gradio's prose styles can make paragraphs inline */
#plan p, #plan li, .item-note, .cov p, .cmp-lede, .cmp-intro { line-height: 1.5; }
#plan .sign .when, #plan .sign .coverage { line-height: 1.4; }
.trip > .fold { margin: 1rem 0 0; }
#plan .sign p, #plan .cov p, #plan .directions { display: flex; }
#plan .sign .when, #plan .sign .coverage { display: block; }
#plan li { font-size: 1rem; }
#plan .schedule-notes li { font-size: .88rem; }
/* Stops are a route: numbered markers joined by a line. */
.stops { margin: 1.5rem .15rem 0; }
.stop { position: relative; display: grid; grid-template-columns: 2.3rem minmax(0, 1fr); column-gap: .9rem; padding-bottom: 1.6rem; }
.stop::before { content: ""; position: absolute; left: calc(1.15rem - 1px); top: 2.5rem; bottom: .2rem; width: 2px;
                background: var(--dd-route); }
.stop:last-child { padding-bottom: .6rem; }
.stop:last-child::before { display: none; }
.stop-mark { display: grid; place-items: center; width: 2.3rem; height: 2.3rem; border-radius: 10px; background: var(--dd-sign);
             color: #fff; font: 600 1.1rem/1 var(--dd-display); }
.dark .stop-mark { box-shadow: inset 0 0 0 1.5px var(--dd-reflect); }
.stop-num { margin: 0; font-size: .9rem; font-weight: 700; color: var(--dd-ok-text); }
.trip:has(.sign-svc) .stop-mark { background: var(--dd-svc-soft); color: var(--dd-svc-text); box-shadow: inset 0 0 0 2px var(--dd-svc); }
.trip:has(.sign-svc) .stop::before { background: var(--dd-svc); opacity: .45; }
.trip:has(.sign-svc) .stop-num { color: var(--dd-svc-text); }
#plan .stop h3 { font-family: var(--dd-display); font-weight: 600; font-size: 1.35rem; line-height: 1.25; margin: .05rem 0 .5rem; text-wrap: balance; }
#plan ul.before li { font-size: .9375rem; }
#plan .stop h4, #plan .fold h4 { font-size: .98rem; margin: 1rem 0 .3rem; }
.visit-time { font-size: 1.12rem; font-weight: 700; margin: 0; }
.visit-label { font-size: .9rem; margin: .1rem 0 0; }
.cty-wait { margin: .6rem 0; padding: .55rem .8rem; border-left: 4px solid var(--dd-amber-border); border-radius: 6px;
            background: var(--dd-amber-bg); color: var(--dd-amber-text); }
.cty-wait strong { color: inherit; }
.visit-warn { font-size: .95rem; margin: .35rem 0 0; padding: .5rem .75rem; border-left: 4px solid var(--dd-amber-border);
              background: var(--dd-amber-bg); color: var(--dd-amber-text); border-radius: 10px; }
.visit-warn.county-only { border-left-color: var(--dd-svc); background: var(--dd-svc-soft); color: var(--dd-ink); }
.schedule-notes { font-size: .88rem; margin: .3rem 0 0; padding-left: 1.1rem; }
#plan ul.bring { list-style: none; margin: .1rem 0 0; padding: 0; }
#plan ul.before { margin: .1rem 0 .4rem; padding-left: 1.15rem; }
#plan li + li { margin-top: .45rem; }
.tick { display: flex; align-items: flex-start; gap: .65rem; cursor: pointer; padding: .2rem 0; }
.tick input { flex: none; display: grid; place-content: center; width: 1.35rem; height: 1.35rem; margin: .1rem 0 0;
              appearance: none; -webkit-appearance: none; cursor: pointer; border: 1.5px solid var(--dd-line) !important;
              border-radius: 5px !important; background: var(--input-background-fill) !important; box-shadow: none !important; }
.tick input:checked { background: var(--dd-accent) !important; border-color: var(--dd-accent) !important; }
.tick input:checked::after { content: ""; width: .7rem; height: .38rem; border-left: 2.5px solid #fff;
                             border-bottom: 2.5px solid #fff; transform: translateY(-18%) rotate(-45deg); }
.tick input:checked + span > strong { text-decoration: line-through; color: var(--dd-muted); }
.bring .why { display: block; font-size: .9rem; }
.before.unknown li { color: var(--dd-amber-text); }
#plan .addr { margin: 0; overflow-wrap: anywhere; font-size: 1rem; }
.directions { align-items: center; gap: .35rem; margin: .4rem 0 0; font-weight: 700; color: var(--dd-ok-text); }
/* Folded detail: rules for the stop (open at first) and official sources (closed at first). */
.fold { margin-top: .9rem; border-top: 1px solid var(--dd-border); }
.fold summary { display: flex; align-items: center; gap: .6rem; min-height: 44px; cursor: pointer; list-style: none; }
.fold summary::-webkit-details-marker { display: none; }
#plan .fold summary h4 { margin: 0; }
.fold-n { font-size: .88rem; }
.fold summary::after { content: ""; margin-left: auto; margin-right: .35rem; width: .55rem; height: .55rem; border-right: 2px solid var(--dd-muted);
                       border-bottom: 2px solid var(--dd-muted); transform: translateY(-25%) rotate(45deg);
                       transition: transform 160ms ease-out; }
.fold[open] summary::after { transform: translateY(15%) rotate(225deg); }
.sources { font-size: .88rem; margin: 0 0 .7rem; overflow-wrap: anywhere; }
/* What isn't on the trip sits apart from the stops, each kind in its own block. */
.not-today, .check-first, .home, .directory { margin: 1.1rem 0 0; padding: .9rem 1rem .5rem; border-radius: 16px; border: 0; }
.not-today, .check-first, .home, .directory, .needs-more, .visit-warn { overflow-wrap: anywhere; }
.not-today, .check-first { background: var(--dd-amber-bg); border-left: 4px solid var(--dd-amber-border); color: var(--dd-amber-text); }
.home { border-radius: 0; border-top: 1px solid var(--dd-border); padding-left: .15rem; padding-right: .15rem; }
.directory { background: var(--dd-svc-soft); border-left: 4px solid var(--dd-svc); }
.directory .fold { border-top-color: color-mix(in srgb, var(--dd-svc) 35%, transparent); }
.not-today a, .check-first a { color: var(--dd-amber-text) !important; }
.check-first .kind, .check-first .fold-n, .check-first .sources { color: var(--dd-amber-text); }
.check-first .fold { border-top-color: var(--dd-amber-border); }
.check-first .fold summary::after { border-color: var(--dd-amber-text); }
#plan .not-today h3, #plan .check-first h3, #plan .home h3, #plan .directory h3, .compare h3 {
  display: flex; align-items: center; gap: .45rem; font-family: var(--dd-display); font-weight: 700; font-size: 1.15rem; margin: 0 0 .3rem; }
.not-today ul, .check-first ul, .home ul, .directory ul { padding-left: 1.15rem; margin: .2rem 0 .5rem; }
.check-first > p, .fix { margin: 0 0 .3rem; }
/* County hazardous-waste block for directory-only towns: plainly marked as county level. */
.county { background: var(--dd-svc-soft); }
.county > p { margin: 0 0 .5rem; }
#plan .county h4 { font-family: var(--dd-display); font-size: 1rem; margin: .7rem 0 .15rem; }
.cty-chip { display: flex; flex-wrap: wrap; align-items: center; gap: .3rem .6rem; }
.cty-date { font-size: .88rem; color: var(--dd-muted); }
.cty-small { font-size: .92rem; color: var(--dd-muted); }
.cty-yes { font-weight: 700; color: var(--dd-svc-text); }
.cty-no, .cty-ask { font-weight: 700; color: var(--dd-amber-text); }
.needs-more { background: var(--dd-amber-bg); border: 0; border-left: 4px solid var(--dd-amber-border);
              border-radius: 16px; padding: 1rem 1.2rem; color: var(--dd-amber-text); }
.needs-more a { color: var(--dd-amber-text) !important; }
#plan .needs-more h2 { display: flex; align-items: center; gap: .45rem; font-family: var(--dd-display); font-size: 1.25rem; margin: 0 0 .3rem; }
.needs-more h2 .ic { color: var(--dd-amber-text); }
.needs-more ul { padding-left: 1.15rem; margin: .4rem 0 0; }
#plan a, .compare a { color: var(--link-text-color); text-underline-offset: 2px; }
#plan li a, #plan p a { padding-left: 0 !important; padding-right: 0 !important; }  /* Gradio pads links in lists */

/* Same pile, two towns */
.compare-box { border: 0 !important; border-radius: 0 !important; background: transparent !important; padding: 2.4rem 0 .5rem !important; margin-top: .6rem; }
.compare-box .compare-box { border: 0 !important; padding: 0 !important; }  /* Gradio repeats the class on an inner div */
.compare-box .styler { background: transparent !important; border: 0 !important; gap: .7rem !important; }
.compare-box button { border: 1.5px solid var(--dd-ink) !important; color: var(--dd-ink) !important;
                      border-radius: 999px !important; min-height: 48px; }
/* The comparison opens with the hook sign again: this is where it pays off. */
.compare-box, .compare-box .styler { overflow: visible !important; }
.cmp-lede { margin: 0; color: var(--dd-muted); }
.cmp-grid { display: grid; grid-template-columns: 1fr 1fr; gap: .75rem; margin-top: .8rem; }
.cmp-col { min-width: 0; }
.cmp-town { display: flex; flex-wrap: wrap; align-items: center; gap: .3rem .5rem; margin: 0; padding: .6rem .85rem;
            border-radius: 14px; background: var(--dd-sign); color: #fff; font: 600 1.05rem/1.25 var(--dd-display); }
.cmp-flag { font: 700 .8rem/1.3 var(--dd-display); padding: .1rem .55rem; border-radius: 999px;
            background: var(--dd-lime); color: #141414; }
.cmp-big { font: 300 2.6rem/1.05 var(--dd-display); letter-spacing: -.03em; margin: .7rem 0 0; }
.cmp-placed { margin: .1rem 0 .55rem; }
.cmp-col ul { list-style: none; padding: 0; margin: 0; }
.cmp-col li { padding: .5rem 0; border-top: 1px solid var(--dd-border); font-size: .96rem; overflow-wrap: anywhere; }
.cmp-col li span { display: block; font-size: .84rem; font-weight: 700; color: var(--dd-ok-text); }
.cmp-col li.cmp-ask span { color: var(--dd-amber-text); }
.cmp-col li.cmp-ask { background: var(--dd-amber-bg); padding: .5rem .6rem; color: var(--dd-amber-text); border-left: 4px solid var(--dd-amber-border); }

/* Before/after slider: the after picture sweeps in from the left as the handle moves right. */
.ba { margin: 3rem 0 0; }
.ba-h { font: 300 clamp(1.9rem, 5vw, 2.6rem)/1.1 var(--dd-display); letter-spacing: -.03em; margin: .55rem 0 1.1rem; text-wrap: balance; }
.ba-stage { position: relative; aspect-ratio: 800 / 420; border-radius: 20px; overflow: hidden; background: #E4DED5;
            user-select: none; -webkit-user-select: none; touch-action: pan-y; }
.ba-before, .ba-after { position: absolute; inset: 0; }
.ba-stage img { display: block; width: 100%; height: 100%; object-fit: cover; pointer-events: none; }
.ba-after { clip-path: inset(0 calc(100% - var(--pos)) 0 0); }
.ba-handle { position: absolute; top: 0; bottom: 0; left: var(--pos); width: 3px; margin-left: -1.5px; background: #141414; pointer-events: none; }
.ba-handle::after { content: "‹ ›"; position: absolute; top: 50%; left: 50%; display: grid; place-items: center;
                    width: 48px; height: 48px; margin: -24px 0 0 -24px; border-radius: 50%; background: var(--dd-lime);
                    box-shadow: inset 0 0 0 2px #141414; color: #141414; font: 700 1.25rem/1 var(--dd-display); }
.ba-tag { position: absolute; top: 14px; padding: .4rem .85rem; border-radius: 999px; font: 600 .9rem/1 var(--dd-display); pointer-events: none; }
.ba-tag-after { left: 14px; background: var(--dd-lime); color: #141414 !important; box-shadow: inset 0 0 0 1.5px #141414; }
.ba-tag-before { right: 14px; background: #262626; color: #FBF7F0 !important; }
.ba-range { position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: ew-resize;
            -webkit-appearance: none; appearance: none; }
.ba-stage:has(.ba-range:focus-visible) { outline: 3px solid var(--dd-focus); outline-offset: 3px; }
.ba-cap { display: grid; grid-template-columns: 1fr 1fr; gap: .5rem 1.4rem; margin-top: .9rem; }
.ba-cap p { margin: 0; color: var(--dd-muted); line-height: 1.5; }
.ba-cap strong { color: var(--dd-ink); }
.ba-note { margin: .6rem 0 0; color: var(--dd-muted); font-size: .9rem; }
@media (max-width: 560px) { .ba-cap { grid-template-columns: 1fr; } .ba-tag { top: 10px; font-size: .82rem; } }
/* ---- Review fixes (2026-12-14) ---- */
/* Information-only signs: ink text on mint. These must beat the white text rules for the verified sign. */
#plan .sign.sign-svc h2, #plan .sign.sign-dir h2, #plan .sign.sign-svc .when, #plan .sign.sign-svc .coverage,
#plan .sign.sign-svc .when strong, #plan .sign.sign-svc .coverage strong, #plan .sign.sign-dir p { color: var(--dd-ink) !important; }
#plan .sign.sign-svc .meter i.off { box-shadow: inset 0 0 0 1.5px var(--dd-svc); }
/* Dark: the information-only sign is outlined, never a second solid teal sign. */
.dark .sign.sign-svc, .dark .sign.sign-dir { background: var(--dd-paper); box-shadow: inset 0 0 0 2px var(--dd-svc); }
/* Fixed-colour tiles keep their own text colour (Gradio's prose rule paints every span with the theme ink). */
.how li span, .hook-towns p, .hook-towns p *, .cmp-flag { color: #141414 !important; }
/* The town tiles are labels, not buttons: small corners, light type, no arrows. */
.hook-towns { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.hook-towns p { border-radius: 6px; font: 300 clamp(1.15rem, 3.4vw, 1.6rem)/1.15 var(--dd-display); letter-spacing: -.02em;
                min-width: 0; overflow-wrap: anywhere; }
.hook-towns .ic { display: none; }
/* The masthead band: one tile per verified area, in the mosaic's colours. */
.hook-areas { grid-template-columns: repeat(auto-fit, minmax(min(100%, 11rem), 1fr)); }
.hook-areas p { flex-direction: column; align-items: flex-start; justify-content: space-between; gap: .35rem;
                text-align: left; min-height: 5.2rem; }
.hook-areas p + p { justify-content: space-between; text-align: left; }
.hook-areas p:nth-child(4n+1) { background: #2BB7AE; }
.hook-areas p:nth-child(4n+2) { background: var(--dd-lime); }
.hook-areas p:nth-child(4n+3) { background: var(--dd-t4); }
.hook-areas p:nth-child(4n+4) { background: var(--dd-t5); }
.hook-areas small { font: 500 .9rem/1.2 var(--dd-body, inherit); letter-spacing: 0; opacity: .85; }
/* Focus: lime ring inside the dark nav pill; rings inside item rows aren't clipped. */
.mast-pill a:focus-visible { outline-color: var(--dd-lime) !important; }
.item-row, .item-row[id] { overflow: visible !important; }
/* 44px targets for stand-alone links and small buttons. */
.mast-pill a, #plan .meta a.dd-jump, .directions a { display: inline-flex; align-items: center; min-height: 44px; }
#trip-step button.sm, .skip { min-height: 44px; }
/* Gradio's 14px defaults leaking through. */
.label-wrap span { font: inherit !important; }
.item-note, #notice p, .cmp-lede, .detail-q label, .detail-q label span { font-size: 1rem !important; }
ul[class*=option] li { font-size: var(--input-text-size) !important; }
#photo [data-testid="block-label"], #photo label { font-size: 1rem !important; }
/* The photo drop zone gets a visible edge (4.1:1). */
#photo, #phone-cam { border: 1.5px dashed var(--dd-line) !important; border-radius: 16px !important; }
/* Eyebrows: regular weight at body size, as in the reference. */
.mast-eyebrow, .eyebrow { font: 400 .95rem/1.4 var(--dd-display); letter-spacing: .02em; }
/* The paint/battery question uses the same pills as the quick picks. */
.detail-q .wrap { gap: .5rem !important; }
.detail-q label { border: 1.5px solid var(--dd-ink) !important; border-radius: 999px !important; background: var(--dd-surface) !important;
                  padding: .45rem 1.1rem !important; font-weight: 600 !important; box-shadow: none !important; }
.detail-q label:has(input:checked) { background: var(--dd-ink) !important; color: var(--dd-paper) !important; }
.detail-q label:has(input:checked) span { color: var(--dd-paper) !important; }
.detail-q label input { position: absolute; opacity: 0; width: 0; height: 0; margin: 0; }
.detail-q label:has(input:focus-visible) { outline: 3px solid var(--dd-focus); outline-offset: 2px; }
/* The busy state reuses the arrow's slot for the spinner, so the label doesn't jump. */
.dd-busy { white-space: nowrap; }
button.primary.dd-busy::before { display: none !important; }
button.primary.dd-busy::after { content: ""; width: 1em; height: 1em; margin-left: .5em; flex: none; box-sizing: border-box;
  border: 2.5px solid currentColor; border-right-color: transparent; border-radius: 50%; background: none;
  -webkit-mask: none; mask: none; animation: dd-spin 700ms linear infinite; }
/* On wider screens the lime and outline pills size to their label, like the reference's call to action. */
@media (min-width: 561px) {
  button.primary, .compare-box button, #trip-step button.sm { width: auto !important; flex: none !important; align-self: flex-start;
                                                              min-width: 0 !important; }
}
a:focus-visible, button:focus-visible, input:focus-visible, textarea:focus-visible, summary:focus-visible {
  outline: 3px solid var(--dd-focus) !important; outline-offset: 2px; transition: none !important; }
/* A list box shows one ring around the whole field, not a second one around the text inside it. */
.step .wrap:has(> .wrap-inner input:focus-visible) { outline: 3px solid var(--dd-focus); outline-offset: 2px; }
.step .wrap > .wrap-inner input:focus-visible { outline: none !important; }
/* A primary action that is working shows a spinner in place; nothing moves. */
.dd-busy { pointer-events: none; }
.dd-busy::before { content: ""; display: inline-block; width: 1em; height: 1em; margin-right: .55em; vertical-align: -.15em;
                   border: 2.5px solid currentColor; border-right-color: transparent; border-radius: 50%;
                   animation: dd-spin 700ms linear infinite; }
@keyframes dd-spin { to { transform: rotate(360deg); } }
@keyframes dd-in { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }
@keyframes dd-flash { from { box-shadow: 0 0 0 4px var(--dd-focus); } to { box-shadow: 0 0 0 4px transparent; } }
.dd-flash { animation: dd-flash 900ms ease-out; border-radius: 10px; }
/* A different town's plan arrived: one 160 ms settle on the summary (town, stops, items placed,
   "need checking"). Its text is already final; only opacity and 4 px of movement change. */
@keyframes dd-arrive { from { opacity: .6; transform: translateY(6px); } to { opacity: 1; transform: none; } }
#plan .trip-head.dd-arrive { animation: dd-arrive 240ms var(--dd-ease); }
@keyframes dd-fill { from { transform: scaleX(0); } to { transform: none; } }
#plan .trip-head.dd-arrive .meter i.on { transform-origin: left; animation: dd-fill 160ms ease-out both;
                                          animation-delay: min(calc(var(--i, 0) * 40ms), 400ms); }
@media (prefers-reduced-motion: reduce) {
  .quick-pick label, .quick-pick label span,
  .quick-pick label:has(input:checked), .quick-pick label:has(input:checked) span { transition: none !important; }
  #plan .trip-head.dd-arrive, #plan .trip-head.dd-arrive .meter i.on { animation: none; }
  #photo-path .label-wrap::after, #about .label-wrap::after { transition: none; }
  .item-row, .dd-flash { animation: none; }
  .fold summary::after { transition: none; }
  .dd-busy::before { animation: none; border-right-color: currentColor; opacity: .6; }
  button.primary.dd-busy::after { animation: none; border-right-color: currentColor; opacity: .6; }
}
@media print {
  .sign, .hook, .cmp-town, .stop-mark, .chip-ok, .band, .hook-towns p { background: none !important; color: #000 !important;
    border: 2px solid #000 !important; box-shadow: none !important; clip-path: none !important; }
  .sign *, .hook *, .cmp-town *, .band * { color: #000 !important; }
  .mosaic, .how, .mast-pill, .ba-range, .ba-handle, .ba-before, .ba-tag { display: none !important; }
  .ba-after { clip-path: none !important; }
  body, .gradio-container, .gradio-container * { color: #000 !important; }
  body, .gradio-container { background: #fff !important; }
  .band, .hook { padding-inline: 1rem !important; border-radius: 12px; }
  .meter i.on { background: #000 !important; }
  .skip, .secondary-actions, #photo-path, #compare-btn, #plan-btn, #suggest-btn { display: none !important; }
}
@media (forced-colors: active) {
  .sign, .hook, .cmp-town, .stop-mark, .chip, .how li, .hook-towns p, button.primary { border: 2px solid CanvasText; }
  .mosaic { display: none; }
  .ba-handle { background: CanvasText; } .ba-stage { border: 2px solid CanvasText; }
  .meter i { forced-color-adjust: none; border: 1.5px solid CanvasText; }
  .meter i.on { background: CanvasText; }
  .band, .hook { padding-inline: 1rem; border: 2px solid CanvasText; border-radius: 12px; }
  button.primary::after { forced-color-adjust: none; background: ButtonText; }
}
@media (max-width: 560px) {
  .gradio-container .main { padding: .75rem 1rem 0 !important; }
  .mast-pill a:not(:first-of-type) { display: none; }
  .mast-eyebrow { margin-top: 1.8rem; }
  .mosaic { grid-template-columns: repeat(8, minmax(0, 1fr)); }
  .mosaic i:nth-child(n+17) { display: none; }
  .hook { padding: 2.2rem 0 2rem; margin-top: 2.2rem; }
  .step { margin-top: 3rem; }
  .how li { min-height: 0; flex-direction: row; align-items: center; gap: .9rem; }
  .stops { margin: 1.2rem .35rem 0; }
  .stop { grid-template-columns: 2rem minmax(0, 1fr); column-gap: .7rem; }
  .stop::before { left: calc(1rem - 1px); top: 2.2rem; }
  .stop-mark { width: 2rem; height: 2rem; font-size: 1rem; }
  .sign { padding: 1.2rem 1.1rem 1.3rem; }
  .hook-sm { padding: 1.1rem 1.1rem 1rem; }
  .hook-towns p { font-size: .98rem; padding: .8rem .85rem; }
  .secondary-actions { flex-direction: column !important; }
  .how { grid-template-columns: 1fr; }
  .secondary-actions > * { flex: 1 1 100% !important; min-width: 0 !important; width: 100% !important; }
  .cmp-grid { grid-template-columns: 1fr; }
}
"""

# One small script. It never changes what the app decides; it only helps people follow it:
# - announces town, review and trip updates to screen readers through one polite live region;
# - shows a spinner on a primary button from the click until its result is on the page;
# - makes "Answer it" / "Change this item" / "Change day" links scroll to the control and focus it;
# - keeps keyboard focus on the page after a row is removed;
# - selects a list box's settled text on focus, click or first key, so typing searches the list;
# - marks the trip summary when a plan for a *different* town arrives. Gradio patches the plan's HTML
#   in place, which drops our data-dd-seen flag, so each update is checked once. The class is removed
#   and styles flushed before re-adding, so a rapid second switch restarts the effect (latest plan wins).
JS = """
() => {
  const calm = window.matchMedia('(prefers-reduced-motion: reduce)');
  const live = document.createElement('div');
  live.id = 'dd-live'; live.className = 'sr-only';
  live.setAttribute('role', 'status'); live.setAttribute('aria-live', 'polite');
  document.body.appendChild(live);
  const said = {};
  const ROWS = ':not(.item-row) > .item-row[id]';  // Gradio nests a second div with the same id and class
  let ready = false;
  setTimeout(() => { ready = true; }, 1500);  // don't read the starting page aloud

  // After a step appears (item rows), bring its heading into view and put focus there, so the next
  // Tab continues from that step. Does nothing when there are no rows to look at.
  window.ddGo = (selector) => {
    const step = document.querySelector(selector);
    if (!step || !step.querySelector(ROWS)) return;
    const head = step.querySelector('.step-h'), title = head && head.querySelector('h2');
    if (!head) return;
    head.scrollIntoView({behavior: calm.matches ? 'auto' : 'smooth', block: 'start'});
    if (title) { title.setAttribute('tabindex', '-1'); title.focus({preventScroll: true}); }
  };

  // Bring something that just changed into view and put focus on its heading.
  window.ddShow = (selector) => {
    const el = document.querySelector(selector);
    if (!el) return;
    el.scrollIntoView({behavior: calm.matches ? 'auto' : 'smooth', block: 'start'});
    const title = el.querySelector('h2');
    if (title) { title.setAttribute('tabindex', '-1'); title.focus({preventScroll: true}); }
  };

  window.ddBusy = (id, on) => {
    const b = document.getElementById(id);
    if (!b) return;
    b.classList.toggle('dd-busy', on);
    b.setAttribute('aria-busy', on ? 'true' : 'false');
  };

  // List boxes (town, visit day, "What it is") show their current choice as text. While that text is
  // a settled choice (not something being typed), focusing, clicking or typing selects all of it first,
  // so typing searches the list instead of landing in the middle of the old text.
  const LIST = '.step .wrap-inner input';
  const settled = new WeakSet();
  const isList = (el) => !!(el && el.matches && el.matches(LIST));
  const pickAll = (box) => { if (document.activeElement === box) box.select(); };
  document.addEventListener('focusin', (e) => {
    if (isList(e.target)) { settled.add(e.target); setTimeout(() => pickAll(e.target), 0); }
  });
  // The town box keeps OneTrip's "ask, don't guess" rule: Enter on a typed name that still matches
  // several towns (and no arrow-key choice) hands the typed text to the app, which asks which town is
  // meant, instead of taking whichever town the list happens to show first.
  let arrowed = false;
  document.addEventListener('input', (e) => { if (isList(e.target)) { settled.delete(e.target); arrowed = false; } });
  // Before/after slider: the value is how much of the "after" picture shows, from the left.
  document.addEventListener('input', (e) => {
    const r = e.target;
    if (!(r.classList && r.classList.contains('ba-range'))) return;
    const v = Number(r.value);
    r.closest('.ba-stage').style.setProperty('--pos', v + '%');
    r.setAttribute('aria-valuetext', v >= 100 ? 'All after' : v <= 0 ? 'All before' : v + '% after');
  });
  // An item's (or the visit day's) list closes when focus leaves it. (Its handler runs only on a real pick now, so nothing else
  // redraws the box on blur; without this its one-line list stayed open after Tab.)
  // Chrome lets Tab land on a scrollable box, and Gradio's open option list is one: Tab went there, Gradio then
  // removed the list, and focus fell to the page. Take open lists out of the Tab order before Tab moves focus.
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Tab') document.querySelectorAll('ul[class*=option]').forEach((u) => { u.tabIndex = -1; });
  }, true);
  // Gradio's page sets <base href="./">, so a plain "#town" link reloads the page (losing answers and the theme).
  // The skip link and the nav links move within the page instead, and put focus where they point.
  document.addEventListener('click', (e) => {
    const a = e.target.closest && e.target.closest('a.skip, .mast-pill a');
    if (!a) return;
    const id = (a.getAttribute('href') || '').replace('#', '');
    const target = id && document.getElementById(id);
    if (!target) return;
    e.preventDefault();
    target.scrollIntoView({block: 'start'});
    const focusable = target.querySelector('input, button, textarea, summary') || target;
    focusable.focus({preventScroll: true});
  });
  document.addEventListener('focusout', (e) => {
    const t = e.target;
    if (t.matches && t.matches('.item-row .wrap-inner input, #day .wrap-inner input'))
      t.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', code: 'Escape', bubbles: true}));
  }, true);
  document.addEventListener('keydown', (e) => {
    const box = e.target;
    if (!isList(box)) return;
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { arrowed = true; return; }
    if (e.key === 'Enter' || e.key === 'Escape') {
      if (e.key === 'Enter' && box.closest('#town') && !settled.has(box) && !arrowed) {
        const options = [...document.querySelectorAll('ul[class*=option] li')].filter((li) => li.offsetParent !== null);
        if (options.length > 1) { e.preventDefault(); e.stopPropagation(); box.blur(); }
      }
      arrowed = false;
      settled.add(box);
      return;
    }
    if (e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey && settled.has(box)) box.select();
  }, true);

  document.addEventListener('click', (e) => {
    if (isList(e.target) && settled.has(e.target)) pickAll(e.target);
    const busy = e.target.closest('#suggest-btn, #plan-btn, #compare-btn, #add-typed-btn');
    if (busy) { window.ddBusy(busy.id, true); setTimeout(() => window.ddBusy(busy.id, false), 8000); }

    const jump = e.target.closest('a.dd-jump');
    if (jump) {
      const target = document.querySelector(jump.getAttribute('href'));
      if (target) {
        e.preventDefault();
        target.scrollIntoView({behavior: calm.matches ? 'auto' : 'smooth', block: 'center'});
        // Land on what still needs an answer: the one-tap choices, then an unanswered question, then the list.
        const question = target.querySelector('.detail-q');
        const field = target.querySelector('.quick-pick input')
          || (question && !question.querySelector('input:checked') && question.querySelector('input'))
          || target.querySelector('input:not([type=hidden]):not([disabled]), textarea, select, button');
        if (field) field.focus({preventScroll: true});
        target.classList.remove('dd-flash'); void target.offsetWidth; target.classList.add('dd-flash');
      }
    }

    // A removed row leaves the page, and keyboard focus with it. Move focus to the row that took its
    // place (its Remove button, so several can be removed in a row), or to the add box when none is left.
    const remove = e.target.closest('button.row-remove');
    if (remove) {
      const at = [...document.querySelectorAll(ROWS)].indexOf(remove.closest(ROWS));
      setTimeout(() => {
        const lost = !document.activeElement || document.activeElement === document.body || !document.activeElement.isConnected;
        if (!lost) return;
        const rows = [...document.querySelectorAll(ROWS)];
        const next = rows[Math.min(at, rows.length - 1)];
        const field = next ? next.querySelector('button.row-remove') : document.querySelector('#add-box textarea, #add-box input');
        if (field) field.focus();
      }, 400);
    }
  });

  let lastTown = null;
  new MutationObserver(() => {
    document.querySelectorAll('[data-dd-announce]').forEach((el) => {
      if (el.offsetParent === null && !el.classList.contains('sr-only')) return;
      const key = el.dataset.ddAnnounce, text = el.textContent.replace(/\\s+/g, ' ').trim();
      if (said[key] === text) return;
      said[key] = text;
      if (ready) live.textContent = text;
    });
    const head = document.querySelector('#plan .trip-head');
    if (!head || head.dataset.ddSeen) return;
    head.dataset.ddSeen = '1';
    const town = (head.querySelector('.trip-where')?.textContent || '').trim();
    head.classList.remove('dd-arrive');
    if (lastTown !== null && town !== lastTown) { void head.offsetWidth; head.classList.add('dd-arrive'); }
    lastTown = town;
  }).observe(document.body, {childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ['data-dd-seen']});

  // A third button in the photo box's icon row (after Upload and Camera): show the phone QR code.
  // Gradio re-draws that row, so the button is put back whenever it goes missing.
  const QR_ICON = '<svg viewBox="0 0 24 24" width="88%" height="88%" fill="currentColor" aria-hidden="true">'
    + '<path d="M3 3h8v8H3zm2 2v4h4V5zm8-2h8v8h-8zm2 2v4h4V5zM3 13h8v8H3zm2 2v4h4v-4zm8-2h2v2h-2zm4 0h4v2h-4z'
    + 'm-4 4h2v4h-2zm4 0h2v2h2v4h-4v-2h2v-2h-2zM6 6h2v2H6zm10 0h2v2h-2zM6 16h2v2H6z"/></svg>';
  const addQrButton = () => {
    const row = document.querySelector('#photo [data-testid="source-select"]');
    const panel = document.querySelector('#phone-link');
    if (!row || !panel || row.querySelector('.dd-qr')) return;
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'icon dd-qr ' + (row.querySelector('button')?.className || '').replace(/\bselected\b/, '');
    btn.setAttribute('aria-label', 'Use your phone\u2019s camera (QR code)');
    btn.setAttribute('title', 'Use your phone\u2019s camera');
    btn.setAttribute('aria-controls', 'phone-link');
    btn.setAttribute('aria-expanded', panel.classList.contains('open') ? 'true' : 'false');
    btn.innerHTML = QR_ICON;
    btn.addEventListener('click', (e) => {
      e.preventDefault(); e.stopPropagation();
      const open = !panel.classList.contains('open');
      panel.classList.toggle('open', open);
      btn.setAttribute('aria-expanded', String(open));
      if (open) panel.scrollIntoView({behavior: calm.matches ? 'auto' : 'smooth', block: 'nearest'});
    });
    row.appendChild(btn);
  };
  new MutationObserver(addQrButton).observe(document.body, {childList: true, subtree: true});
  addQrButton();
}
"""

MARK = ('<svg viewBox="0 0 40 40" aria-hidden="true"><rect x="1" y="1" width="38" height="38" rx="9" fill="var(--dd-sign)"/>'
        '<rect x="4.5" y="4.5" width="31" height="31" rx="6" fill="none" stroke="#fff" stroke-opacity=".9" stroke-width="1.6"/>'
        '<path d="M20 10v14m-6-5.5 6 6 6-6M12 30h16" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" '
        'stroke-linejoin="round"/></svg>')


def join_and(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def planned_counties():
    """Counties where OneTrip plans county-level hazardous waste trips today, for at least one town that isn't verified."""
    return [name for name, c in pl.COUNTY_HHW["counties"].items() if cp.plannable(c, today())
            and any(row["county"] == name and g not in RULESETS for g, row in pl.TOWNS.items())]


def coverage_tiles():
    """(name, detail) per verified area: each county with several verified towns, then single towns by name."""
    tiles = []
    for county, towns in GROUPED.items():
        every = len(towns) == sum(1 for row in pl.TOWNS.values() if row["county"] == county)
        tiles.append((county, f"{'all ' if every else ''}{len(towns)} towns"))
    tiles += [(r["town"]["name"], r["town"]["county"]) for r in RULESETS.values() if r["town"]["county"] not in GROUPED]
    return tiles


def hook_sign(_towns=None):
    """The signature: a full-width black band with the hook, then one tile per verified area (all of them, not two)."""
    if len(RULESETS) < 2:
        return ""
    tiles = "".join(f"<p><span>{esc(name)}</span><small>{esc(detail)}</small></p>" for name, detail in coverage_tiles())
    return (f'<div class="hook band"><p class="eyebrow">Same pile of stuff.</p>'
            f'<p class="hook-line">{len(RULESETS)} NJ towns. Different plans.</p>'
            f'<div class="hook-towns hook-areas" aria-label="Where trip planning is verified">{tiles}</div></div>')


def hook_markup(legend, towns, extra="", eyebrow=""):
    """The hook: an optional eyebrow, a legend, then one tile per town (the names are decoration; the legend says it)."""
    top = f'<p class="eyebrow">{eyebrow}</p>' if eyebrow else ""
    pair = (f'<div class="hook-towns" aria-hidden="true"><p>{icon("up-left")}{esc(towns[0])}</p>'
            f'<p>{esc(towns[1])}{icon("up-right")}</p></div>') if len(towns) == 2 else ""
    return f'<div class="hook{extra}">{top}<p class="hook-line">{legend}</p>{pair}</div>'


# Decorative block mosaic (the reference's colours). A fixed pattern so the page looks the same on every load.
MOSAIC_PATTERN = "152634215364412536251643361524543162263415"


def mosaic():
    colours = {"1": "--dd-t1", "2": "--dd-t2", "3": "--dd-t3", "4": "--dd-t4", "5": "--dd-t5", "6": "--dd-t6"}
    cells = "".join(f'<i style="--c:var({colours[c]})"></i>' for c in MOSAIC_PATTERN[:24])
    return f'<div class="mosaic" aria-hidden="true">{cells}</div>'


def verified_towns_text(strong=False):
    """'35 Burlington County towns, all 33 Ocean County towns and Old Bridge Township' (single towns by name)."""
    wrap = (lambda t: f"<strong>{esc(t)}</strong>") if strong else (lambda t: t)
    parts = []
    for county, towns in GROUPED.items():
        every = len(towns) == sum(1 for row in pl.TOWNS.values() if row["county"] == county)
        parts.append(wrap(f"{'all ' if every else ''}{len(towns)} {county} towns"))
    parts += [wrap(r["town"]["name"]) for g, r in RULESETS.items() if r["town"]["county"] not in GROUPED]
    return ", ".join(parts[:-1]) + " and " + parts[-1] if len(parts) > 1 else "".join(parts)


def masthead():
    towns = HOOK_TOWNS
    verified = verified_towns_text(strong=True)
    counties = [c.replace(" County", "") for c in planned_counties()]
    named = ", ".join(counties[:-1]) + (" and " if len(counties) > 1 else "") + counties[-1] if counties else ""
    county_line = (f"In the other towns across {esc(named)} {'counties' if len(counties) > 1 else 'County'}, it also plans "
                   "county-level drop-off trips for hazardous waste, from the county's own pages; those towns' own "
                   "rules aren't verified. " if counties else "")
    county_line += ("Every town in all 21 New Jersey counties gets its county's hazardous waste program, with dates "
                    "only when the county has posted them. ")
    how = ('<ol class="how" aria-label="How it works">'
           "<li><span>1</span>Type your stuff, or snap a photo</li>"
           "<li><span>2</span>Confirm what each item is</li>"
           "<li><span>3</span>Get one trip from official rules</li></ol>")
    bar = ('<nav class="mast-bar" aria-label="OneTrip"><div class="mast-pill">'
           f'<p class="mast-brand">{MARK}OneTrip</p><a href="#town">Plan a trip</a><a href="#about">Sources</a></div></nav>')
    return (f'<a class="skip" href="#town">Skip to Step 1: your town</a>'
            f'<header class="mast">{bar}<p class="mast-eyebrow">New Jersey household drop-off planner</p>'
            "<h1>Turn a pile of stuff into one verified drop-off trip.</h1>"
            '<p class="mast-lede">Type what you want to get rid of, or snap a photo of it. OneTrip suggests what each thing is, you confirm it, '
            "and your town's official rules decide where it goes.</p>"
            f'<p class="mast-cov">Trip planning is verified for {verified}. {county_line}Everything else points to the '
            "official directory, and OneTrip says so.</p>"
            + mosaic() + how + before_after() + hook_sign(towns) + "</header>")


STEP_TILES = ("var(--dd-t2)", "var(--dd-t3)", "var(--dd-t4)", "var(--dd-t1)")


def step_heading(n, title, sub=""):
    return (f'<div class="step-h"><p class="eyebrow" aria-hidden="true"><span class="step-n" style="--c:{STEP_TILES[n - 1]}">'
            f'</span>Step {n} of 4</p><h2><span class="sr-only">Step {n} of 4: </span>{title}</h2></div>'
            + (f'<p class="step-sub">{sub}</p>' if sub else ""))


def photo_readiness():
    """Says plainly whether a photo will suggest anything. Suggestions stay off until a photo model has
    passed the phone-photo test and been approved (see photo.load_enabled_model)."""
    if PHOTO_MODEL is None:
        return (f'<div class="cov"><span class="chip chip-off">{icon("camera")}Photo suggestions: off</span>'
                "<p>OneTrip won't guess from a picture right now. A photo adds a row that "
                "<strong>you label yourself</strong>. It's read on this "
                "computer and deleted right away.</p></div>")
    return (f'<div class="cov"><span class="chip chip-ask">{icon("camera")}Photo suggestions: on, still in testing</span>'
            "<p>One item per photo. OneTrip suggests what it is and <strong>you confirm it</strong>. It hasn't been "
            "tested on phone photos yet, so check each suggestion. The photo is read on this computer and deleted "
            "right away.</p></div>")


def town_choices():
    """Every New Jersey town, verified ones first and marked."""
    verified = sorted(((f"{pl.label(g)} (verified)", g) for g in RULESETS), key=lambda c: c[0])
    others = sorted(((pl.label(g), g) for g in pl.TOWNS if g not in RULESETS), key=lambda c: c[0])
    return verified + others


def plain(**kwargs):
    """An HTML block without Gradio's own frame or padding."""
    return gr.HTML(container=False, padding=False, js_on_load=None, **kwargs)


def busy_off(elem_id, go=""):
    """Client-side only: stop the button's spinner and, if asked, bring the next step into view."""
    then = f" window.ddGo && window.ddGo('{go}');" if go else ""
    return f"() => {{ window.ddBusy && window.ddBusy('{elem_id}', false);{then} }}"


gr.set_static_paths(paths=[ASSETS])  # the before/after pictures

with gr.Blocks(title="OneTrip", analytics_enabled=False) as demo:
    rows_state = gr.State([])
    town_state = gr.State(CHESTERFIELD)
    quiet = {"show_progress": "hidden"}  # the buttons show their own working state (see JS)

    plain(value=masthead(), elem_id="masthead")

    with gr.Column(elem_classes="step"):
        plain(value=step_heading(1, "Where are you?"))
        town_dd = gr.Dropdown(town_choices(), value=CHESTERFIELD, label="Town or ZIP code (New Jersey)",
                              allow_custom_value=True, filterable=True, elem_id="town",
                              info="Start typing a town, or type a 5-digit ZIP code and press Enter. No street address needed.")
        town_html = plain(value=town_status(CHESTERFIELD), elem_id="town-note")
        town_pick = gr.Radio([], label="Which town do you mean?", visible=False, elem_classes="quick-pick")

    with gr.Column(elem_classes="step"):
        plain(value=step_heading(2, "What are you getting rid of?"))
        items_box = gr.Textbox(label="Your items", info="One item per line, in your own words.",
                               lines=4, placeholder="For example:\n" + EXAMPLE, elem_id="items")
        items_err = plain(elem_id="items-error")
        suggest_btn = gr.Button("Suggest items", variant="primary", elem_id="suggest-btn")
        with gr.Row(elem_classes="secondary-actions"):
            example_btn = gr.Button("Load the two-town example", size="sm", min_width=150)
            add_btn = gr.Button("Pick items from a list instead", size="sm", min_width=150)
        with gr.Column(elem_id="photo-path"):
            plain(value='<h3 class="photo-h">Or snap a photo <span>(optional)</span></h3>')
            plain(value=photo_readiness(), elem_id="photo-ready")
            photo_in = gr.Image(label="One item per photo", sources=["upload", "webcam"], type="filepath",
                                height=220, elem_id="photo", buttons=[],
                                placeholder="Drop a photo here or click to upload. On a phone you can use the camera.")
            if phone.ENABLED:
                pair_state, phone_token = gr.State(""), gr.State(None)
                phone_qr = plain(elem_id="phone-link")
                phone_timer = gr.Timer(2)
            else:
                plain(value='<div class="phone-card"><p class="phone-h">' + icon("camera") + "Use your phone\u2019s "
                            "camera</p><p>Start OneTrip with <code>python app.py --phone</code>, and this shows a QR "
                            "code. Scan it with a phone on the same Wi-Fi, and each photo you take appears here.</p></div>",
                      elem_id="phone-link")

    with gr.Column(visible=False, elem_classes="step", elem_id="review") as step2:
        plain(value=step_heading(3, "Check each item",
                                 "OneTrip suggests what each one is. You confirm it before any rule is looked up."))
        review_html = plain(elem_id="review-line")
        status_md = gr.Markdown(elem_id="notice")
        groups, hints, dropdowns, radios, quicks, removes = [], [], [], [], [], []
        for i in range(MAX_ITEMS):
            with gr.Group(visible=False, elem_classes="item-row", elem_id=f"row-{i}") as group:
                hint = gr.HTML(elem_classes="item-hint", js_on_load=None)
                quick = gr.Radio([], label="Which one is it?", visible=False, elem_classes="quick-pick")
                dropdown = gr.Dropdown(ITEM_CHOICES, value=None, label="What it is", interactive=True)
                radio = gr.Radio([], label="Follow-up question", visible=False, elem_classes="detail-q")
                remove = gr.Button("Remove this item", size="sm", elem_classes="row-remove")
            groups.append(group)
            hints.append(hint)
            dropdowns.append(dropdown)
            radios.append(radio)
            quicks.append(quick)
            removes.append(remove)
        with gr.Row(elem_classes="add-row"):
            add_box = gr.Textbox(label="Add another item", placeholder="for example: old towels", max_lines=1,
                                 scale=4, elem_id="add-box")
            add_typed_btn = gr.Button("Add", scale=1, min_width=90, elem_id="add-typed-btn")

    with gr.Column(visible=False, elem_classes="step", elem_id="trip-step") as step3:
        plain(value=step_heading(4, "Pick a day and get your plan"))
        day_dd = gr.Dropdown(day_choices(), value="", label="Visit day", elem_id="day",
                             info="Pick a day to check published closures and set-day items. Change it any time to compare.")
        plan_btn = gr.Button("Make my trip plan", variant="primary", visible=False, elem_id="plan-btn")
        plan_html = gr.HTML(PLAN_PLACEHOLDER, elem_id="plan", js_on_load=None)
        with gr.Group(visible=False, elem_classes="compare-box", elem_id="compare") as compare_box:
            plain(value=hook_markup(f'{icon("swap")}Same pile, two towns', [],  # the button names the other town
                                    " hook-sm cmp-intro"))
            compare_btn = gr.Button("Compare", elem_id="compare-btn")
            compare_html = plain(elem_id="compare-result")
            switch_btn = gr.Button("Show the full plan", size="sm", visible=False)
        download_btn = gr.DownloadButton("Download trip checklist", visible=False, size="sm")

    with gr.Accordion("How OneTrip works, sources, and what still needs checking", open=False, elem_id="about"):
        gr.Markdown(about_markdown())
    plain(value='<p class="foot band"><strong>Check before you go.</strong>OneTrip uses town and public facility addresses '
                "only and never asks for your home address. Rules and hours can change, so check the official sources "
                "before you go. Built for Arbiter Hacks V1 with Python, scikit-learn and Gradio.</p>")

    row_outputs = ([rows_state, status_md, plan_html] + groups + hints + dropdowns + radios + quicks
                   + [step2, step3, download_btn, plan_btn])
    plan_inputs = [rows_state, town_state, day_dd] + dropdowns + radios
    extras = [download_btn, compare_box, compare_btn, compare_html, switch_btn]
    shown = [plan_html] + plan_inputs
    edit_outputs = [review_html, plan_html] + extras

    def edited(event):
        """After any change to the rows: refresh the review line and a plan that is showing."""
        return event.then(after_edit, shown, edit_outputs, **quiet)

    edited(suggest_btn.click(items_feedback, items_box, items_err, **quiet
                             ).then(suggest_items, items_box, row_outputs, **quiet)
           ).then(None, None, None, js=busy_off("suggest-btn", go="#review"))
    to_review = "() => { window.ddGo && window.ddGo('#review'); }"
    edited(example_btn.click(load_example, None, [items_box, day_dd], **quiet
                             ).then(lambda: "", None, items_err, **quiet
                                    ).then(suggest_example, None, row_outputs, **quiet)).then(None, None, None, js=to_review)
    edited(add_btn.click(add_item, rows_state, row_outputs, **quiet)).then(None, None, None, js=to_review)
    for trigger in (add_typed_btn.click, add_box.submit):
        edited(trigger(add_typed, [add_box, rows_state], row_outputs + [add_box], **quiet)
               ).then(None, None, None, js=busy_off("add-typed-btn"))
    # input = user-driven only (upload, camera capture, clear); clearing the box ourselves does not re-fire it
    # The photo box shows Gradio's own "working" overlay while the picture is read.
    edited(photo_in.input(add_photo, [photo_in, rows_state], row_outputs + [photo_in],
                          show_progress="full", show_progress_on=[photo_in])
           ).then(None, None, None, js="() => { window.ddGo && window.ddGo('#review'); }")
    for i, (group, dropdown, radio, hint, quick, remove) in enumerate(zip(groups, dropdowns, radios, hints, quicks, removes)):
        # select, not input: Gradio fires a dropdown's input event on blur even when nothing changed, which
        # wiped the row's answer (and the trip) for anyone moving through the page with Tab.
        edited(dropdown.select(lambda item, texts, i=i: (detail_update(item), chosen_hint(texts, i, item, None),
                                                        gr.update(value=None)),
                              [dropdown, rows_state], [radio, hint, quick], **quiet))
        edited(quick.input(lambda item, texts, i=i: (gr.update(value=item), detail_update(item),
                                                     chosen_hint(texts, i, item, None)),
                           [quick, rows_state], [dropdown, radio, hint], **quiet))
        edited(radio.input(lambda detail, item, texts, i=i: chosen_hint(texts, i, item, detail),
                           [radio, dropdown, rows_state], hint, **quiet))
        edited(remove.click(lambda texts, i=i: remove_row(i, texts), rows_state,
                            [rows_state, group, hint, dropdown, radio, quick, plan_btn, status_md], **quiet))

    plan_btn.click(make_plan, plan_inputs, plan_html, **quiet
                   ).then(after_plan, shown, extras, **quiet).then(None, None, None, js=busy_off("plan-btn"))
    compare_btn.click(show_compare, plan_inputs, [compare_html, switch_btn, compare_btn], **quiet
                      ).then(None, None, None, js=busy_off("compare-btn"))
    # Changing the town or the day re-plans an existing trip, so the same items can be compared:
    # same pile of stuff, two towns (or two days), two different plans.
    town_outputs = [town_state, town_html, town_pick]
    # always_last: a town or day entered while the previous one is still planning runs next, instead of
    # being dropped (Gradio's default), so the plan always matches the latest town in the box.
    latest = {"trigger_mode": "always_last", **quiet}
    changes = [town_dd.input(on_town, town_dd, town_outputs + [town_dd], **latest),
               town_pick.input(choose_town, town_pick, town_outputs, **latest
                               ).then(lambda geoid: gr.update(value=geoid), town_state, town_dd, **quiet),
               day_dd.input(lambda: None, None, None, **latest),
               switch_btn.click(switch_town, town_state, town_outputs + [town_dd], **latest)]
    refreshed = [change.then(refresh_all, shown, [plan_html] + extras, **quiet) for change in changes]
    # "Show the other town's full plan" is pressed below the plan, so bring the new plan into view.
    refreshed[-1].then(None, None, None, js="() => { window.ddShow && window.ddShow('#plan .sign'); }")
    demo.load(lambda: gr.update(choices=day_choices()), None, day_dd)  # keep the day list current
    if phone.ENABLED:  # QR code -> phone page -> photo waits in memory -> this page adds it as a row
        demo.load(start_pairing, None, [pair_state, phone_qr], **quiet)
        phone_timer.tick(phone_poll, pair_state, phone_token, **quiet)
        edited(phone_token.change(pull_phone_photo, [pair_state, rows_state], row_outputs, **quiet)
               ).then(None, None, None, js=to_review)

if phone.ENABLED:
    with demo.route("Phone camera", "/phone", show_in_navbar=False):
        phone_code, phone_sent = gr.State(""), gr.State(0)
        plain(value=f'<header class="phone-mast"><p class="mast-brand">{MARK}OneTrip</p>'
                    "<h1>Send a photo to your computer</h1></header>")
        phone_msg = plain(elem_id="phone-msg")
        phone_cam = gr.Image(label="One item per photo", sources=["upload"], type="filepath", height=260,
                             elem_id="phone-cam", buttons=[], placeholder="Tap here, then choose Take Photo.")
        plain(value='<p class="phone-note">The photo goes straight to the computer that showed the QR code. '
                    "OneTrip reads it there and deletes it right away. You confirm every item on the computer.</p>")
        demo.load(phone_page_load, None, [phone_code, phone_msg], **{"show_progress": "hidden"})
        phone_cam.input(send_phone_photo, [phone_cam, phone_code, phone_sent], [phone_msg, phone_cam, phone_sent],
                        show_progress="full", show_progress_on=[phone_cam])


if __name__ == "__main__":
    options = dict(theme=THEME, css=CSS, js=JS, head=HEAD, favicon_path=str(Path(__file__).parent / "assets" / "dropday-mark.svg"))
    if not phone.ENABLED:
        demo.launch(**options)
    else:
        # --phone: try a temporary public Gradio link so the QR code works on any network. If Gradio can't make
        # one, the app still listens on the home network, and the QR code uses this computer's Wi-Fi address.
        try:
            demo.launch(server_name="0.0.0.0", share=True, prevent_thread_lock=True, **options)
        except Exception as err:
            print(f"Couldn't make a public link ({err}). The QR code will use this computer's Wi-Fi address.", flush=True)
            demo.launch(server_name="0.0.0.0", prevent_thread_lock=True, **options)
        phone.public_url = demo.share_url
        print(f"Phone link: {phone.public_url or 'same Wi-Fi only'}", flush=True)
        demo.block_thread()
