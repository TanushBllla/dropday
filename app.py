"""OneTrip web app (Gradio Blocks).

Flow: add items -> the model suggests what each one is -> the user confirms or
corrects it (and answers follow-up questions like paint type) -> the verified
rules for the person's town (data/rules*.json) build a trip plan grouped by facility.
Towns OneTrip hasn't verified get the official directory instead (data/nj/statewide.json).

Run with:  python app.py
"""

import html
import json
import os
import re
import time
import tempfile
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import quote_plus

import county_plan as cp
from before_after import ASSETS, before_after, picture
import gradio as gr

import model as ml
import phone_link as phone
import detect as dt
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
# Light (statewide-only) layers plan a place from its state's programs alone: the app still plans them, but counts and
# lists only places planned from their own town's or county's official pages.
LIGHT_DIRS = {f.parent.name for f in rl.DATA.glob("*/county.json") if json.loads(f.read_text(encoding="utf-8")).get("light")}
LIGHT = {g for g, name in pl.STATEWIDE["verified_towns"].items() if Path(name).parent.name in LIGHT_DIRS}
FULL = [g for g in RULESETS if g not in LIGHT]
FULL_SET = set(FULL)
ALL_STATES = sorted({pl.state_of(g) for g in RULESETS}, key=lambda s: (s != "NJ", pl.STATE_NAMES[s]))
HOOK_TOWNS = [RULESETS[g]["town"]["name"] for g in (CHESTERFIELD, OLD_BRIDGE) if g in RULESETS]  # the two-county demo
def area_of(geoid):
    """Where a town is counted on the page: its county in New Jersey, its state elsewhere."""
    return pl.TOWNS[geoid]["county"] if pl.state_of(geoid) == "NJ" else pl.STATE_NAMES[pl.state_of(geoid)]


BY_COUNTY = {}  # county -> its verified towns, by name
for _g in sorted(FULL, key=lambda g: RULESETS[g]["town"]["name"]):
    BY_COUNTY.setdefault(RULESETS[_g]["town"]["county"], []).append(_g)
BURLINGTON = BY_COUNTY.get("Burlington County", [])
BY_AREA = {}
for _g in BY_COUNTY.values():
    for _t in _g:
        BY_AREA.setdefault(area_of(_t), []).append(_t)
GROUPED = dict(sorted(((c, t) for c, t in BY_AREA.items() if len(t) > 2), key=lambda ct: -len(ct[1])))  # areas listed as a count; 1-2 towns are named
AREA_SIZE = {}
for _t in pl.TOWNS:
    AREA_SIZE[area_of(_t)] = AREA_SIZE.get(area_of(_t), 0) + 1
COVERED_STATES = sorted({pl.state_of(g) for g in FULL}, key=lambda s: (s != "NJ", pl.STATE_NAMES[s]))
LOOKUP_STATES = sorted({row["state"] for row in pl.TOWNS.values()}, key=lambda s: (s != "NJ", pl.STATE_NAMES[s]))
NEW_ENGLAND = {"CT", "MA", "ME", "NH", "RI", "VT"}


def states_phrase(states):
    """'New Jersey', 'New Jersey and Rhode Island', or 'New Jersey, Delaware and New England' once three or more
    New England states are in."""
    ne = [s for s in states if s in NEW_ENGLAND]
    names = [pl.STATE_NAMES[s] for s in states if s not in NEW_ENGLAND or len(ne) < 3] + (["New England"] if len(ne) >= 3 else [])
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


WHERE = "the US" if len(LOOKUP_STATES) >= 50 else states_phrase(LOOKUP_STATES)   # where the town box finds towns
MAX_ITEMS = 8
ITEM_CHOICES = [(info["label"], item_id) for item_id, info in RULES["items"].items()]
EXAMPLE = "a dead Chromebook\nthe plastic bags my groceries came in\nhalf a can of paint"
STALE_AFTER_DAYS = 90  # after this, the trip summary warns that the rules need re-checking
PLAN_PLACEHOLDER = '<p class="placeholder">Your trip shows up here after you press Make my trip plan.</p>'


# ---------- text helpers ----------

def lower_first(text):
    """'Compact fluorescent (CFL, ...)' -> 'compact fluorescent (CFL, ...)': keeps short forms like CFL and AC."""
    return text[:1].lower() + text[1:]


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


def route_link(addresses):
    """One Google Maps link with every stop in order. There is no starting point in it on purpose: Google Maps
    uses the person's own location, or the page script adds the address they typed, in their browser only."""
    *on_the_way, last = addresses
    return directions_link(last) + "&travelmode=driving&waypoints=" + quote_plus("|".join(on_the_way))


def one_route(plan):
    """The addresses for one drive, or None when the stops can't share a trip (or Maps on a phone can't hold them)."""
    stops = plan["stops"]
    together = (plan["day_windows"] if plan["day"] else
                plan["shared_windows"] and not any("event_dates" in s["facility"] for s in stops))
    return [s["facility"]["address"] for s in stops] if 2 <= len(stops) <= 4 and together else None


def route_button(plan):
    addresses = one_route(plan)
    if not addresses:
        return ""
    every = "both stops" if len(addresses) == 2 else f"all {len(addresses)} stops"
    return (f'<div class="route-go"><a class="btn-primary" href="{html.escape(route_link(addresses))}" target="_blank" '
            f'rel="noopener">Get directions to {every}</a><p>Google Maps opens with every stop added in order. It starts '
            "from your address if you typed one, or from where you are.</p></div>")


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
    return esc(f"{name} ({lower_first(entry['detail'])})" if entry.get("detail") else name)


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
                        "local policy on file for empty spray cans, so it will tell you who to ask.")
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
    chosen = label(item_id) + (f" ({lower_first(detail)})" if detail else "")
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
    return append_rows(texts, [(text, hint, value, choices)], status)


def append_rows(texts, rows, status):
    """Add rows after the existing ones. Each row is (text, hint function, suggested item or None, one-tap choices)."""
    texts = list(texts)
    updates = [[gr.update()] * MAX_ITEMS for _ in range(5)]
    for n, (text, hint, value, choices) in enumerate(rows):
        free = [k for k, t in enumerate(texts) if t is None]  # slots left by removed rows
        if len(texts) < MAX_ITEMS:
            i = len(texts)
            texts.append(text)
        elif free:
            i = free[0]
            texts[i] = text
        elif n == 0:
            return row_noop(texts, f"OneTrip plans up to {MAX_ITEMS} items at a time. Remove one to add another.")
        else:
            left = len(rows) - n
            status = (f"OneTrip plans up to {MAX_ITEMS} items at a time, so {left} more "
                      f"{'item' if left == 1 else 'items'} in the photo didn't fit. " + status)
            break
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


# ---------- photo path: one row per kind of item in the photo, a suggestion only ----------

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
        more = f" OneTrip saw about {s['count']} of these." if s.get("count", 1) > 1 else ""
        if s["status"] == "sure":
            best = f"<strong>{esc(label(s['preselect']))}</strong>"
            if rl.question(RULES, s["preselect"]):
                return row_card(heading, "detail", f"The photo looks like {best} ({score}).{more} A photo can't show "
                                "the type, so answer the question below. Change it if that's wrong.")
            return row_card(heading, "matched", f"The photo looks like {best} ({score}).{more} Change it below if that's wrong.")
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
    """One opened photo -> one new editable row for each kind of item OneTrip sees in it."""
    found = dt.suggest(img, lambda part: ph.suggest(PHOTO_MODEL, part)) if PHOTO_MODEL else [ph.suggest(None, img)]
    n = len({t.split(",")[0] for t in texts if t and t.startswith("Photo ")}) + 1
    names = [f"Photo {n}, item {k}" for k in range(1, len(found) + 1)] if len(found) > 1 else [f"Photo {n}"]
    seen = (f"OneTrip saw {len(found)} kinds of items. Remove any that aren't there, and add anything it missed."
            if len(found) > 1 else "Check the photo's suggestion below and answer any questions.")
    status = (f"{seen} {where} has already been deleted. "
              "Pressing **Make my trip plan** confirms the items as they're shown.")
    return append_rows(texts, [(name, photo_hint(s), s["preselect"], s["choices"]) for name, s in zip(names, found)], status)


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
               "<strong>Take Photo</strong>. A photo can show one item or a few. Each one goes to the item list on your computer.</p>")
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


# ---------- where: town or ZIP (the states in the lookup). A street address is optional and stays in the browser ----------

def town_note(kind, chip, body):
    """The line under the town box. kind: ok (verified), dir (directory only) or ask (needs a fix)."""
    mark = {"ok": "check", "dir": "book", "ask": "alert"}[kind]
    return (f'<div class="cov cov-{kind}" data-dd-announce="town"><span class="chip chip-{kind}">{icon(mark)}{chip}</span>'
            f"<p>{body}</p></div>")


def town_status(geoid):
    if not geoid:
        return ""
    name = f"<strong>{esc(pl.label(geoid))}.</strong>"
    if geoid in LIGHT:
        state = pl.STATE_NAMES.get(pl.state_of(geoid), "your state")
        return town_note("dir", "Statewide guidance", f"{name} OneTrip hasn't read this area's local pages yet. It shows "
                         f"which official {esc(state)} programs take each item and where to look up the nearest site.")
    if pl.is_verified(geoid):
        return town_note("ok", "Ready to plan", f"{name} OneTrip can plan your whole trip here, "
                         "using official local policies.")
    program = pl.county_program(geoid)
    if cp.plannable(program, today()):
        return town_note("dir", "County level only", f"{name} OneTrip doesn't cover this town's own policies yet. It can plan a "
                         "trip for the hazardous waste items your county's drop-off takes, and points you to the "
                         "official directory for everything else.")
    county_too = pl.county_confirmed(program, today())
    waiting = pl.county_waiting(program, today())
    return town_note("dir", "Directory only", f"{name} OneTrip doesn't cover this town's own policies yet. Instead of planning stops, it "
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
        return None, town_note("ask", "Town needed", f"Type a town or ZIP code in {WHERE}."), hide
    if re.match(r"\s*\d+\s+[A-Za-z]", query):
        return (None, town_note("ask", "Looks like a street address", "Type it in the street address box below instead, "
                                "then press <strong>Use this address</strong>."), hide)
    return (None, town_note("ask", "Not found", f"No town or ZIP code in {WHERE} matches “{esc(query.strip())}”. "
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


def on_address(place, town):
    """The optional street address. The page script keeps the address in the browser and sends only `place`: its ZIP
    code or town name ("" when it has neither, None when the box is empty)."""
    keep = (town, gr.update(), gr.update(), gr.update())
    if place is None:
        return (town, town_note("ask", "Address needed", "Type a street address first, or just pick your town above."), *keep[2:])
    if not place:
        return (town, town_note("ask", "No ZIP code in that address", "Add the ZIP code so OneTrip can find your town, or "
                                "keep the town picked above. Your directions will start from that address."), *keep[2:])
    geoid, note, picker = resolve_town(place)
    if geoid:  # mail addresses can name a neighbouring town, so say where this came from
        source = "ZIP code" if place.isdigit() else "town name"
        note = note.replace("</p></div>", f" Found from the {source} in your address. If that isn't your town, pick yours above.</p></div>")
    return geoid, note, picker, gr.update(value=geoid)


def other_town(town):
    """The verified town to compare with: the other county's demo town, so the two plans come from different
    rules (Old Bridge for every Burlington town, Chesterfield for Old Bridge). None when there isn't one."""
    pick = CHESTERFIELD if town == OLD_BRIDGE else OLD_BRIDGE
    return pick if pick in RULESETS and pick != town else next((g for g in FULL if g != town), None)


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
              f"press **Compare with {other}** to see the same pile under another town's policies.")
    return out


# ---------- step 3: view your trip ----------

def day_choices(today_override=None):
    """'Any day' plus the next six weeks. Past dates are never offered."""
    start = today_override or today()
    days = [start + timedelta(days=i) for i in range(42)]
    return [("Any day", "")] + [(day_label(d), d.isoformat()) for d in days]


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
        return needs_more("Choose your town", "Pick your town in step 1 so OneTrip knows which local policies apply. "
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
    return esc(entry["label"] + (f", {lower_first(entry['detail'])}" if entry.get("detail") else ""))


def next_event(stop):
    """The earliest upcoming date among a stop's items (for one-day events and set-day items)."""
    dates = [e["next_date"] for e in stop["items"] if e.get("next_date")]
    return min(dates, key=lambda n: n[0]) if dates else (None, None)


def visit_block(stop, day, first):
    """Visit time first: the verified day window, or clearly labeled regular hours or event date."""
    f = stop["facility"]
    if day is None and "event_dates" in f:
        when, status = next_event(stop)
        return (f'<p class="visit-time">{day_label(when)}: {times(status["hours"])}</p>'
                '<p class="visit-label">One-day event. Pick that day above to plan around it.</p>')
    if day is None:
        lines = "<br>".join(esc(p) for p in format_hours(f["regular_hours"]).split("; "))
        return (f'<p class="visit-time">{lines}</p><p class="visit-label">Regular hours. '
                "Pick a day above to check for closures.</p>")
    status = stop["status"]
    out = f'<p class="visit-time">{day_label(day)}: {times(status["hours"])}</p>'
    if status["status"] == "uncertain":
        reason = status["reason"]
        out += f'<p class="visit-warn" role="note">{esc(reason[:1].upper() + reason[1:])}. Call or check before you go.</p>'
    elif not f.get("closures_checked", True):
        out += ('<p class="visit-warn" role="note">Regular hours. OneTrip hasn\'t checked this site\'s holiday '
                "closures, so call or check before you go.</p>")
    else:
        kind = "One-day event." if "event_dates" in f else "Open that day. No closures posted."
        out += f'<p class="visit-label">{kind}' + (" Go here first: it closes earlier." if first else "") + "</p>"
    return out


# Words that mean a note changes what the person has to do. Those notes always stay in view; the rest fold away.
CONDITION = re.compile(r"\b(only|must|never|no|not|up to|under|limit|fee|labeled|unlabeled|doesn't|don't|aren't|isn't|stopped|call|depends?)\b|\$", re.I)
PAPERS = re.compile(r"\b(proof|IDs?|I\.D\.|identification|license|stickers?|permit|must|limit(ed)?|required)\b|\bID\b|no exceptions|no entry", re.I)


# Who or what is turned away at the gate, and facts about the trip itself (closed, how many visits, how to pay).
GATE = re.compile(r"\b(vehicles?|trucks?|trailers?|rentals?|rented|commercial|contractors?)\b", re.I)
TRIP_NOTE = re.compile(r"\bclosed (on )?((all|every) )?holidays?\b|\bclosed (thanksgiving|christmas)\b"
                       r"|\b(visits?|loads?|trips?)\b[^.]*\bper (day|month)\b|\bcash\b", re.I)
AS_PRINTED = re.compile(r"hours as (printed|published)", re.I)
# Notes about one kind of item show only when that item is going to this stop.
ITEM_NOTES = ((re.compile(r"^paint\b", re.I), {"paint", "motor_oil"}),
              (re.compile(r"^lithium\b", re.I), {"battery"}))


def bring_line(entry, day):
    line = f'<strong>{item_name(entry)}</strong> <span class="kind">({item_kind(entry)})</span>'
    if CONDITION.search(entry["why"]):
        line += f'<span class="why">{esc(entry["why"])}</span>'
    if day is None and entry.get("only_dates") and entry.get("next_date"):
        when, status = entry["next_date"]
        line += f'<span class="why"><strong>Only on set days.</strong> Next: {day_label(when)}, {times(status["hours"])}.</span>'
    # A real checkbox, so people can tick items off as they load the car. It isn't saved anywhere.
    return (f'<label class="tick"><input type="checkbox" aria-label="Packed: {html.escape(entry["text"] or entry["label"])}">'
            f"<span>{line}</span></label>")


def need_to_know(stop):
    """Splits a stop's policies in two: what everyone must see before driving there (who can use it, which vehicles
    are turned away, papers to bring, holidays, visit limits, how to pay, how to pack an item) and the rest, which
    waits under "More details"."""
    f = stop["facility"]
    items = {e.get("item") for e in stop["items"]}

    def about_this_trip(line):
        """True or False for a note about one kind of item, None for a note about everything."""
        return next((bool(ids & items) for pattern, ids in ITEM_NOTES if pattern.search(line)), None)

    show = [e for n, e in enumerate(f["eligibility"])
            if n == 0 or PAPERS.search(e) or (GATE.search(e) and about_this_trip(e) is not False)]
    show += [x for x in f["schedule_notes"] if not AS_PRINTED.match(x) and (about_this_trip(x) or TRIP_NOTE.search(x))]
    show += list(f["prep"]) + [p for e in stop["items"] for p in e.get("prep", [])]
    return list(dict.fromkeys(show)), [e for e in f["eligibility"] if e not in show]


def stop_block(n, stop, day, first, rules):
    """One stop, in the order people need it: when, where, what to bring, what to know. Everything else folds."""
    f = stop["facility"]
    show, rest = need_to_know(stop)
    known = "before" if f.get("eligibility_known", True) else "before unknown"
    phone = f'<br>Phone {esc(f["phone"])}' if f["phone"] else ""
    plain_why = [f"{item_name(e)}: {esc(e['why'])}" for e in stop["items"] if not CONDITION.search(e["why"])]
    more = "".join(f"<h4>{title}</h4>{bullet_list(lines)}" for title, lines in (
        ("Other policies", [esc(x) for x in rest]), ("About the hours", [esc(x) for x in f["schedule_notes"] if x not in show]),
        ("Why this stop", plain_why)) if lines)
    sources = source_links(f["sources"] + [sid for e in stop["items"] for sid in e["sources"]], rules["sources"])
    return (f'<section class="stop"><span class="stop-mark" aria-hidden="true">{n}</span><div class="stop-body">'
            f'<p class="stop-num">Stop {n}</p><h3>{esc(f["name"])}</h3>'
            + visit_block(stop, day, first)
            + f'<p class="addr">{esc(f["address"])}{f'<br><span class="muted">{esc(f["where"])}</span>' if f["where"] else ""}{phone}</p>'
            + f'<p class="directions">{icon("pin")}{link(directions_link(f["address"]), "Directions to this stop")}</p>'
            + f'<h4>Bring</h4>{bullet_list((bring_line(e, day) for e in stop["items"]), "bring")}'
            + (f"<h4>Good to know</h4>{bullet_list((esc(x) for x in show), known)}" if show else "")
            + (f'<details class="fold more"><summary><h4>More details</h4></summary>{more}</details>' if more else "")
            + sources + "</div></section>")


def summary_block(plan, rules):
    stops, day = plan["stops"], plan["day"]
    county_only = rules.get("scope") == cp.SCOPE
    plural = "" if len(stops) == 1 else "s"
    lead = "County-level drop-off trip" if county_only else "Your trip"
    title = f"{lead} for {day_label(day)}: {len(stops)} stop{plural}" if day else f"{lead}: {len(stops)} stop{plural}"
    routed = sum(len(s["items"]) for s in stops) + len(plan["home"])
    total = routed + len(plan["check_first"]) + sum(len(s["items"]) for s in plan["not_this_day"])
    day_text = day_label(day) if day else "Any day"
    meter = "".join(f'<i class="{"on" if k < routed else "off"}" style="--i:{k}"></i>' for k in range(total))
    basis = "using the county program's official pages (county level only)." if county_only else ""
    said = (f"{'County-level drop-off' if county_only else 'Trip'} plan for {rules['town']['name']}, {day_text}: "
            f"{len(stops)} stop{plural}, {routed} of {total} sorted.")
    out = [f'<div class="sign{" sign-svc" if county_only else ""}"><div class="sign-ctx"><p class="trip-where">{icon("pin")}{esc(rules["town"]["name"])}, '
           f'{esc(rules["town"]["county"])}</p><p class="trip-day">{icon("calendar")}{day_text}</p></div>'
           f'<h2>{title}</h2>',
           f'<p class="coverage"><span class="meter" aria-hidden="true">{meter}</span>'
           f'<strong>{routed} of {count(range(total))} sorted</strong> {basis}</p>'
           f'<span class="sr-only" data-dd-announce="trip">{esc(said)}</span>']
    notes_from = len(out)  # everything after this is a notice, shown under the sign
    if county_only:
        out.append(f'<p class="visit-warn county-only" role="note"><strong>County level only.</strong> OneTrip doesn\'t '
                   f"cover {esc(rules['town']['name'])}'s own policies yet. This trip covers only the items "
                   f"{esc(rules['town']['county'])}'s program lists as accepted at its year-round site. Your town's own drop-off site and "
                   "curbside pickup aren't checked here, so everything else is under “Needs checking”.</p>")
    if rules["town"].get("geoid") in LIGHT:
        state = pl.STATE_NAMES.get(pl.state_of(rules["town"]["geoid"]), "your state")
        out.append(f'<p class="visit-warn county-only" role="note"><strong>Statewide guidance only.</strong> OneTrip '
                   f"hasn't read {esc(rules['town']['county'])}'s or {esc(rules['town']['name'])}'s own pages yet, so it plans no "
                   f"local stop. Each item below says which official {esc(state)} program takes it and where to look up "
                   "the nearest site.</p>")
    weekly = [s for s in stops if "event_dates" not in s["facility"]]
    events = [s for s in stops if "event_dates" in s["facility"]]
    if not stops:
        out.append("<p class=\"when\">No stop on this trip. See below for what to do with each item.</p>")
    elif day and any(s["status"]["status"] == "uncertain" for s in stops):
        out.append(f'<p class="when"><strong>{day_label(day)} is a holiday, so call first.</strong> '
                   "The times below are regular hours.</p>")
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
        shared = "".join(f"<span>{d} {format_time(s)}–{format_time(e)}</span>" for d, s, e in plan["shared_windows"])
        out.append(f'<p class="when">{both} are open at these times:<strong class="when-list">{shared}</strong></p>')
    elif plan["shared_windows"] is not None:
        out.append('<p class="when">These stops are never open at the same time '
                   "during regular hours, so plan a separate trip for each one.</p>")
    elif weekly and not events:
        out.append('<p class="when">Go any time it\'s open. The hours are below.</p>')
    if not day and events:
        when, _ = next_event(events[0])
        out.append(f'<p class="when">Includes a one-day event on <strong>{day_label(when)}</strong>. '
                   "Pick that day above to plan around it.</p>")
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
    meta = f"Policies checked {checked:%b} {checked.day}, {checked.year}."
    compare = (' <a class="dd-jump" href="#compare">Compare towns</a>'
               if not county_only and other_town(next((g for g, r in RULESETS.items() if r is rules), None)) else "")
    out.append(f'<p class="meta">{meta} <a class="dd-jump" href="#town">Change town</a> '
               f'<a class="dd-jump" href="#day">Change day</a>{compare}</p>')
    if days_old > STALE_AFTER_DAYS:
        out.append(f'<p class="visit-warn" role="note">These policies were checked {days_old} days ago and '
                   "may be out of date. Check the sources before you go.</p>")
    # The sign holds the headline lines ("when" sentences); warnings sit under it in their own color.
    sign = [x for x in out[:notes_from]] + [x for x in out[notes_from:] if 'class="when"' in x]
    rest = [x for x in out[notes_from:] if 'class="when"' not in x]
    return '<header class="trip-head">' + "".join(sign) + "</div>" + "".join(rest) + "</header>"


def format_plan(plan, rules=None):
    rules = rules or RULES
    day = plan["day"]
    out = [summary_block(plan, rules), route_button(plan)]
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
        return f"{name}: not a county hazardous-waste item. Check your town's policies in Recycle Coach."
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
                   f'<span class="fold-n">{len(program["who"])} polic{"y" if len(program["who"]) == 1 else "ies"}</span></summary>'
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
                   f'<span class="fold-n">{len(program["who"])} polic{"y" if len(program["who"]) == 1 else "ies"}</span></summary>'
                   + bullet_list(esc(w) for w in program["who"]) + "</details>")
    if program.get("phone"):
        out.append(f'<p class="cty-small">Questions: {esc(program["phone"])}</p>')
    sources = {str(i): src for i, src in enumerate(program["sources"])}
    out.append(source_links(sources, sources) + "</section>")
    return "".join(out)


def directory_lines(geoid):
    """Where to check a town's own rules (places.directory): New Jersey's Recycle Coach page and county coordinator,
    or another state's own directory and recycling office."""
    d = pl.directory(geoid)
    return [(link(url, text) if url else esc(text)) + esc(rest) for url, text, rest in d["lines"]], d


def directory_links(geoid):
    lines, d = directory_lines(geoid)
    return (f'<section class="directory"><h3>{icon("book")}Where to check your town\'s policies</h3>' + bullet_list(lines)
            + source_links(d["ids"], d["sources"]) + "</section>")


def format_directory(geoid, confirmed, day=None):
    """Result for a town OneTrip hasn't verified. In a county OneTrip can plan (county_plan.plannable), a
    county-level hazardous waste trip; otherwise the county's hazardous waste program (county level only).
    Then the official directory. Never town stops or town hours."""
    plan, county_rules = cp.build(geoid, RULES, confirmed, day, today())
    if plan is not None:
        trip = format_plan(plan, county_rules)
        return trip[:-len("</div>")] + directory_links(geoid) + "</div>"
    links, d = directory_lines(geoid)
    block = county_block(geoid, confirmed)
    program = pl.county_program(geoid)
    waiting = pl.county_waiting(program, today())
    items = "" if block and (not waiting or program["accepts"]) else ('<section class="home"><h3>' + icon("list") + "Your confirmed items</h3>" + bullet_list(
        f"<strong>{item_name({**c, 'label': label(c['item'])})}</strong> "
        f"<span class=\"kind\">({item_kind({**c, 'label': label(c['item'])})})</span>" for c in confirmed) + "</section>")
    return ('<div class="trip"><header class="trip-head"><div class="sign sign-dir"><div class="sign-ctx">'
            f'<p class="trip-where">{icon("pin")}{esc(pl.label(geoid))}</p></div><h2>Directory only</h2>'
            f'<span class="sr-only" data-dd-announce="trip">Directory only for {esc(pl.label(geoid))}.</span></div>'
            '<p class="visit-warn county-only" role="note">OneTrip doesn\'t cover this town\'s own policies yet, so it won\'t '
            "suggest town stops, town hours or a visit day. "
            + ("Below is your county's hazardous waste program from its own page (it hasn't posted upcoming dates yet), "
               "then the official directory for everything else.</p>" if waiting and block else
               "Below is your county's hazardous waste drop-off, confirmed on the county's own page, then the official directory for everything else.</p>"
               if block else "Use the official directory below.</p>")
            + '<p class="meta"><a class="dd-jump" href="#town">Change town</a></p></header>'
            + block
            + f'<section class="directory"><h3>{icon("book")}Where to check your town\'s policies</h3>' + bullet_list(links) + "</section>"
            + items
            + source_links(d["ids"], d["sources"]) + "</div>")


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
                    f'<p class="cmp-placed"><strong>{routed} of {count(range(total))} sorted</strong></p>'
                    f'<ul>{"".join(rows)}</ul></div>')
    when = f"on {day_label(day)}" if day else "on any day (regular hours)"
    return (f'<section class="compare">'
            f'<p class="cmp-lede" data-dd-announce="compare">The same {count(confirmed)} and the same answers, {when}. '
            "Every difference comes from each town's official policies.</p>"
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
           f"Policies last checked {checked.isoformat()}. Hours can change: check the sources before you go.", ""]
    if rules.get("scope") == cp.SCOPE:
        out[2:2] = [f"COUNTY LEVEL ONLY: OneTrip doesn't cover {rules['town']['name']}'s own policies yet. This covers only the items "
                    f"{rules['town']['county']}'s program lists as accepted at its year-round site. Check everything else "
                    "with your town."]
    if day and any(s["status"]["status"] == "uncertain" for s in plan["stops"]):
        out += [f"{day_label(day)} is a holiday, so call first. The times below are regular hours.", ""]
    elif day and plan["day_windows"]:
        start, end = plan["day_windows"][0]
        out += [f"Go between {format_time(start)} and {format_time(end)}, when all stops are open.", ""]
    elif plan["shared_windows"]:
        out += ["Open at the same time (regular hours): "
                + "; ".join(f"{d} {format_time(s)}-{format_time(e)}" for d, s, e in plan["shared_windows"]), ""]
    if one_route(plan):
        out += [f"Directions to every stop: {route_link(one_route(plan))}", ""]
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
            out += [f"[ ] {e['text'] or e['label']} ({e['label']}{', ' + lower_first(e['detail']) if e.get('detail') else ''})"]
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
    researched = {}   # areas built by scripts/build_county_rules.py: summed up once, each town's own sources are in its plan
    for geoid, rules in RULESETS.items():
        folder = pl.STATEWIDE["verified_towns"][geoid].partition("/")[0]
        if "/" in pl.STATEWIDE["verified_towns"][geoid] and folder not in ("burlington", "ocean", "monmouth", "sussex"):
            researched.setdefault(rules["town"]["county"] if pl.state_of(geoid) == "NJ" else area_of(geoid), []).append(rules)
            continue
        if (geoid in BURLINGTON and geoid != CHESTERFIELD
                or any(geoid in BY_COUNTY.get(c, [])[1:] for c in ("Ocean County", "Monmouth County", "Sussex County"))):
            continue
        sources = "\n".join(f"- [{s['title']}]({s['url']}), last checked {s['last_checked']}"
                            for s in rules["sources"].values())
        flags = "\n".join(f"- **{f['topic']}:** {f['detail']}" for f in rules["verification_flags"])
        towns.append(f"**{rules['town']['name']}, {rules['town']['county']}: official sources**\n{sources}\n\n"
                     f"**Still to double-check**\n{flags}")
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
    for county, prefix, shared, none in (
            ("Ocean County", "ocean_", "county sources", "no town drop-off; county centers only"),
            ("Monmouth County", "monmouth_guide", "county sources", "no town page found; county sites only"),
            ("Sussex County", "scmua_", "SCMUA sources", "no town page found; SCMUA only")):
        rest = []
        for geoid in BY_COUNTY.get(county, [])[1:]:
            rules = RULESETS[geoid]
            first = RULESETS[BY_COUNTY[county][0]]["sources"]
            own = [s for k, s in rules["sources"].items() if not (k.startswith(prefix) or k in first)]
            flags = [f for f in rules["verification_flags"] if f["topic"].startswith("How OneTrip")]
            line = f"- **{rules['town']['name']}:** " + (", ".join(f"[{s['title']}]({s['url']}), checked {s['last_checked']}" for s in own) or none)
            rest.append(line + "".join(f"\n  - {f['detail']}" for f in flags))
        if rest:
            towns.append(f"**The other {county} towns: official sources** (each also uses the {shared} listed under "
                         f"{RULESETS[BY_COUNTY[county][0]]['town']['name']})\n" + "\n".join(rest))
    for area, group in sorted(researched.items()):
        shared = set(group[0]["sources"]).intersection(*(r["sources"] for r in group[1:]))
        listed = "\n".join(f"- [{s['title']}]({s['url']}), last checked {s['last_checked']}"
                           for k, s in group[0]["sources"].items() if k in shared)
        towns.append(f"**{area}: {len(group)} towns, each read from its own official pages and checked by a second reader.** "
                     "Each town's own sources and notes are listed with its trip plan. Shared sources:\n" + listed)
    town_text = "\n\n".join(towns)
    other = [s for s in LOOKUP_STATES if s != "NJ"]
    other_states_text = (f"In {join_and([pl.STATE_NAMES[s] for s in other])}, a town OneTrip doesn't cover gets that state's "
                         "own official directory and recycling office.\n" if other else "")
    unverified = {row["county"] for g, row in pl.TOWNS.items() if g not in RULESETS}  # counties not fully verified
    shown = [name for name, c in pl.COUNTY_HHW["counties"].items() if pl.county_confirmed(c, today()) and name in unverified]
    planned = planned_counties()
    planned_text = (f"In the other towns of {join_and(planned)}, it plans county-level drop-off trips: only the items the "
                    "county program's own page lists as accepted at its year-round site, with its published hours, marked "
                    '"County level only". OneTrip doesn\'t cover those towns\' own policies yet.\n' if planned else "")
    info_only = [n for n in shown if n not in planned]
    county_text = (f'For towns in {join_and(info_only)}, it also shows the county\'s hazardous waste drop-off, marked '
                   '"County level only". A county is shown only when its official page gave the accepted items and a '
                   "place with a time that is still ahead.\n" if info_only else "")
    waiting = [n for n, c in pl.COUNTY_HHW["counties"].items() if pl.county_waiting(c, today())]
    county_text += (f"In the other {len(waiting)} counties ({', '.join(waiting)}), it shows the county's hazardous waste "
                    "program and policies from its own page, with \"No upcoming dates posted yet\" and no date, time or place "
                    "until the county posts one. All 21 counties were last read on "
                    f"{pl.COUNTY_HHW['dates_rechecked']['on']}. {pl.COUNTY_HHW['dates_rechecked']['note'].split('. ', 1)[1]}\n"
                    if waiting else "")
    photo_text = ("Photo suggestions are off, so a photo only adds a row that you label yourself. Photos are read on "
                  "this computer and deleted right away." if PHOTO_MODEL is None else
                  "A photo suggests one of seven kinds of item (laptop, plastic bags, cardboard or paper, paint, battery, "
                  "spray can, clothes or shoes) for you to confirm. It uses a pretrained image network (MobileNetV3 "
                  "Small) with a scikit-learn logistic regression trained on 9,168 reviewed photos from open datasets. "
                  "It got 92.4% of 1,833 held-out photos right, but those came from the same datasets, so that number "
                  "is optimistic. " + ("A published object detector (OWLv2, not trained by OneTrip) finds several items "
                  "in one photo, including kinds the first model doesn't know, and each becomes its own row. Those "
                  "newer kinds are only offered, never filled in. On 120 test collages of 2 to 4 items it offered "
                  "240 of 345 items, and 10 of its 120 filled-in rows were wrong. Collages aren't real photos of a "
                  "pile, so expect less. " if dt.available() else "") +
                  "**It hasn't been tested on phone photos yet**, which is why it only suggests: you "
                  "confirm every item, a spray can is never pre-filled, and the town's policies still decide the trip. "
                  "Photos are read on this computer and deleted right away.")
    extra = sum(len(ml.load_examples(ml.ROOT / e["path"])[0]) for e in CONFIG["settings"].get("extra_training", []))
    built = ("TF-IDF word features plus small pretrained word embeddings, with logistic regression, trained on "
             f"{n_train} starter phrases written for this project and {extra:,} item names from Toronto's public "
             "Waste Wizard list") if extra else (
             f"TF-IDF features + logistic regression, trained on {n_train} synthetic starter phrases written for this project")
    return f"""
**How it works.** A small machine-learning model ({built}) suggests what each line is. You confirm or
correct every suggestion. Only then does OneTrip look up the official policy for that item in your town. The
model never decides where anything goes.

**When OneTrip asks instead of guessing.** It leaves the answer blank and shows one-tap choices when
the model's top score is below {POLICY['min_score']}, when its top two guesses are look-alike items that score
close together (like paper vs. plastic bags, or a battery vs. the device it came out of), when one line
names several items, when a spray can doesn't say what's inside, and always for words that could mean two
things ("bags", "sacks", "notebook", "oil"). These cutoffs were chosen on validation data, not test data.
Paint and batteries always get a follow-up question, because the type changes where they go.
The model score ranks the model's guesses. It is not the chance that the guess is right.

**Where OneTrip plans trips.** Full trips: {verified_towns_text()}.
{planned_text}For every other New Jersey town it shows the official directory instead: NJDEP's Recycle Coach page and
county recycling coordinator ([NJDEP list]({pl.STATEWIDE["sources"]["njdep_coordinators"]["url"]})).
{other_states_text}
{county_text}Town and ZIP lookup uses Census 2020 data; Census ZIP areas approximate USPS ZIP codes.

{town_text}

**Photos.** {photo_text}

{"**Data credit.** Contains information licensed under the Open Government Licence – Toronto (Waste Wizard item names, used to train the item model)." + chr(10) + chr(10) if extra else ""}**Privacy.** OneTrip needs only a town or ZIP code. A street address is optional: it stays in your browser, OneTrip gets only its ZIP code or town name, and the full address goes to Google Maps only when you open directions.
"""


# ---------- look: "Jersey Notice", a public notice in New Jersey's state colours ----------
# trip green and buff on newsprint, set like the notice board outside a municipal building. Three colours carry
# meaning and nothing decorative uses them: solid trip green = verified, act on it; buff with a DASHED edge =
# information only; rust with a SOLID left rule = check first. The words and an icon always say it too.
# Archivo (wide, heavy) for headings and the one big number; Public Sans for everything people read.
# Prompt and spec: docs/redesign/. Built with the taste-skill, no-ai-design-slop and frontend-design skills.

THEME = gr.themes.Base(
    primary_hue="green",
    neutral_hue="slate",
    font=[gr.themes.GoogleFont("Public Sans", weights=(400, 600, 700)), "system-ui", "sans-serif"],
).set(
    body_background_fill="#F6F3EC",          # newsprint
    body_background_fill_dark="#0F1319",
    background_fill_primary="#FFFFFF",
    background_fill_primary_dark="#181D26",
    background_fill_secondary="#FFFFFF",
    background_fill_secondary_dark="#181D26",
    block_background_fill="transparent",
    block_background_fill_dark="transparent",
    block_border_width="0px",
    block_padding="0px",
    block_border_color="#DCD6C8",
    block_border_color_dark="#262D38",
    border_color_primary="#DCD6C8",
    border_color_primary_dark="#262D38",
    body_text_color="#14181F",               # 16.1:1 on the paper
    body_text_color_dark="#ECEEF2",          # 16.0:1
    body_text_color_subdued="#4F5663",       # 6.7:1
    body_text_color_subdued_dark="#A7AEBA",  # 8.3:1
    block_label_text_color="#14181F",
    block_label_text_color_dark="#ECEEF2",
    block_title_text_color="#14181F",
    block_title_text_color_dark="#ECEEF2",
    block_title_text_weight="700",
    block_title_text_size="1rem",
    block_info_text_size="0.95rem",
    input_background_fill="#FFFFFF",
    input_background_fill_dark="#181D26",
    input_border_width="1.5px",
    input_border_color="#7A8290",            # 3.9:1 against the input fill
    input_border_color_dark="#6D7686",       # 3.7:1
    input_border_color_hover="#14181F",
    input_border_color_hover_dark="#ECEEF2",
    input_border_color_focus="#1A5F38",
    input_border_color_focus_dark="#8CCFA5",
    input_radius="10px",
    input_text_size="1.0625rem",
    input_placeholder_color="#4F5663",       # 7.4:1 on white
    input_placeholder_color_dark="#A7AEBA",
    color_accent="#1A5F38",
    color_accent_soft="#E1F0E5",
    color_accent_soft_dark="#132E1E",
    checkbox_border_color="#7A8290",         # unchecked radios and boxes need a 3:1 edge
    checkbox_border_color_dark="#6D7686",
    checkbox_background_color_selected="#1A5F38",
    checkbox_background_color_selected_dark="#8CCFA5",
    checkbox_border_color_selected="#1A5F38",
    checkbox_border_color_selected_dark="#8CCFA5",
    checkbox_label_background_fill="#FFFFFF",
    checkbox_label_background_fill_dark="#181D26",
    checkbox_label_border_color="#7A8290",
    checkbox_label_border_color_dark="#6D7686",
    checkbox_label_text_color_selected="#FFFFFF",
    checkbox_label_text_color_selected_dark="#0F1319",
    button_primary_background_fill="#1A5F38",          # trip green, white text 8.1:1
    button_primary_background_fill_dark="#8CCFA5",
    button_primary_background_fill_hover="#124627",
    button_primary_background_fill_hover_dark="#A9DDBC",
    button_primary_border_color="#1A5F38",
    button_primary_border_color_dark="#8CCFA5",
    button_primary_text_color="#FFFFFF",
    button_primary_text_color_dark="#0F1319",
    button_secondary_background_fill="#FFFFFF",
    button_secondary_background_fill_dark="#181D26",
    button_secondary_background_fill_hover="#ECEAE5",
    button_secondary_background_fill_hover_dark="#232A35",
    button_secondary_border_color="#14181F",
    button_secondary_border_color_dark="#A7AEBA",
    button_secondary_text_color="#14181F",
    button_secondary_text_color_dark="#ECEEF2",
    button_large_radius="10px",
    button_large_text_weight="700",
    button_large_text_size="1.0625rem",
    button_small_radius="10px",
    button_small_text_weight="700",
    button_small_text_size="0.95rem",
    button_small_padding="0.55rem 1.1rem",
    link_text_color="#1A5F38",               # 7.4:1
    link_text_color_dark="#8CCFA5",          # 8.7:1
    link_text_color_hover="#124627",
    link_text_color_hover_dark="#CFEBD8",
    button_border_width="1.5px",
    block_radius="14px",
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
STATIC = Path(__file__).parent / "static"  # page scripts, served by gr.set_static_paths like the pictures


def motion_loader():
    """Loads the local GSAP files, then motion.js, in that order. With reduced motion it loads nothing, and a
    missing file hides nothing: the finished page is the default and only motion.js changes it."""
    names = ("vendor/gsap.min.js", "vendor/ScrollTrigger.min.js", "motion.js")
    # ?v= is the file's save time, so a browser never keeps an old copy after an edit
    urls = [f"gradio_api/file=static/{name}?v={int((STATIC / name).stat().st_mtime)}" for name in names]
    return ("<script>(function(){if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;"
            + repr(urls) + ".forEach(function(u){var s=document.createElement('script');s.src=u;s.async=false;"
            "document.head.appendChild(s);});})();</script>")


HEAD = (LIGHT_FIRST + '<link rel="preconnect" href="https://fonts.googleapis.com">'
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
        '<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,500..800&family=Public+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">'
        + motion_loader())

CSS = """
/* Light mode stays light on a computer set to dark: Gradio's page style paints the body from the system setting. */
html:not(.dark) body:not(.dark) { background: var(--body-background-fill) !important; color: var(--body-text-color) !important; }
/* Tokens (Jersey Notice). Light: newsprint, near-black blue ink. Ratios are on the paper unless noted. */
:root { --dd-paper: #F6F3EC; --dd-surface: #FFFFFF; --dd-ink: #14181F; --dd-muted: #4F5663;      /* 16.1, 6.7 */
        --dd-line: #7A8290; --dd-border: #DCD6C8;                                               /* 3.9 control edge on white; hairline */
        --dd-green: #1A5F38; --dd-green-hover: #124627; --dd-green-soft: #E1F0E5; --dd-sign-sub: #CFEBD8; /* white 8.1; blue text 7.4 */
        --dd-sign-fill: #1A5F38; --dd-buff: #E2C98F; --dd-on-green: #FFFFFF;                     /* buff on blue 5.0; text on a blue fill 8.1 */
        --dd-info-soft: #F4EAD3; --dd-info-text: #5C4512; --dd-info-edge: #8A6A22;              /* 7.6; dashed edge 4.6 */
        --dd-ask-soft: #FCE4DE; --dd-ask-text: #8A2E0C; --dd-ask-edge: #B8461F;                 /* 7.0; solid edge 4.8 */
        --dd-band: #14181F; --dd-band-ink: #F6F3EC; --dd-band-muted: #B9BEC8;                   /* 16.1; 9.5 */
        --dd-off-bg: #ECE9E2; --dd-off-text: #3D424B; --dd-route: #C9C2B3; --dd-focus: #1A5F38;
        --dd-shadow: 0 1px 1px rgba(20, 24, 31, .04), 0 6px 16px -8px rgba(20, 24, 31, .14);
        --dd-reflect: rgba(255, 255, 255, .9); --dd-ease: cubic-bezier(.22, 1, .36, 1);
        --dd-display: "Archivo", "Public Sans", system-ui, sans-serif; --dd-body: "Public Sans", system-ui, sans-serif; }
.dark { --dd-paper: #0F1319; --dd-surface: #181D26; --dd-ink: #ECEEF2; --dd-muted: #A7AEBA;     /* 16.0, 8.3 */
        --dd-line: #6D7686; --dd-border: #262D38;                                               /* 3.7 on surface */
        --dd-green: #8CCFA5; --dd-green-hover: #A9DDBC; --dd-green-soft: #132E1E; --dd-sign-sub: #CFEBD8;
        --dd-sign-fill: #1A5F38; --dd-buff: #EBD7A6; --dd-on-green: #0F1319;                     /* the sign keeps trip green + a light ring; on blue 8.7 */
        --dd-info-soft: #2A2315; --dd-info-text: #EBD7A6; --dd-info-edge: #B8995A;
        --dd-ask-soft: #33190E; --dd-ask-text: #F6B99C; --dd-ask-edge: #D9784D;
        --dd-band: #070A0E; --dd-band-ink: #ECEEF2; --dd-band-muted: #A7AEBA;
        --dd-off-bg: #252B35; --dd-off-text: #E1E4EA; --dd-route: #343C49; --dd-focus: #F0CF78; --dd-shadow: none; }
/* Old names point at the new tokens. Declared on .dark too, so they re-resolve there (Gradio sets .dark below :root). */
:root, .dark { --dd-sign: var(--dd-sign-fill); --dd-sign-soft: var(--dd-sign-sub); --dd-accent: var(--dd-green);
  --dd-accent-hover: var(--dd-green-hover); --dd-lime: var(--dd-buff); --dd-ok-text: var(--dd-green); --dd-ok-soft: var(--dd-green-soft);
  --dd-svc: var(--dd-info-edge); --dd-svc-text: var(--dd-info-text); --dd-svc-soft: var(--dd-info-soft);
  --dd-amber-bg: var(--dd-ask-soft); --dd-amber-text: var(--dd-ask-text); --dd-amber-border: var(--dd-ask-edge); }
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
.step-h, #plan .sign { scroll-margin-top: 5.5rem; }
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
/* ==== Jersey Notice (2026-12-14): one system over the rules above. Prompt and spec: docs/redesign/. ==== */
.gradio-container, .gradio-container .prose { --font: var(--dd-body); font-family: var(--dd-body); }
body, .gradio-container { font-size: 1.0625rem; line-height: 1.5; }
.ic { stroke-width: 1.75; }
.cmp-big, .hook-num, .visit-time, .when, .stop-mark, .meta, .cty-date, .hook-areas small, .step-n, .how li span, .mast-fact {
  font-variant-numeric: tabular-nums lining-nums; }

/* Masthead: a plain bar with a hairline, then a left-aligned notice. */
.mast { padding: 0; }
.mast-bar { min-height: 56px; border-bottom: 1px solid var(--dd-border); }
.mast-pill { display: flex; width: 100%; justify-content: space-between; padding: 0; border-radius: 0; background: none; color: var(--dd-ink); }
.mast-brand { padding: 0; background: none; border-radius: 0; color: var(--dd-ink); font-family: var(--dd-display); font-weight: 800; font-size: 1.125rem; line-height: 1; font-stretch: 112%; gap: .55rem; }
.mast-brand svg { width: 28px; height: 28px; }
.mast-brand svg rect:first-child { fill: var(--dd-green); }
.dark .mast-brand svg rect:first-child { fill: var(--dd-sign-fill); }
.mast-links { display: inline-flex; gap: .25rem; }
.mast-pill a { color: var(--dd-ink) !important; font-size: 1rem; font-weight: 600; padding: 0 .6rem; border-radius: 0; background: none !important;
               text-decoration: underline; text-decoration-thickness: 1px; text-underline-offset: 4px; }
.mast-pill a:hover { text-decoration-thickness: 2px; }
.mast-pill a:focus-visible { outline-color: var(--dd-focus) !important; }
.mast-hero { padding: 3rem 0 0; }
.mast-eyebrow, .eyebrow { font-family: var(--dd-body); font-weight: 600; font-size: .9375rem; line-height: 1.4; letter-spacing: 0; text-transform: none; color: var(--dd-muted); }
.mast-eyebrow { margin-top: 0; }
.mast h1 { font-family: var(--dd-display); font-weight: 800; font-size: clamp(2.4rem, 8.2vw, 4.25rem); line-height: 1.02; font-stretch: 112%; letter-spacing: -.02em;
           margin: .7rem 0 0; max-width: 14ch; color: var(--dd-ink); }
.mast-lede { margin: 1.2rem 0 0; max-width: 38ch; font-size: 1.2rem; line-height: 1.5; }
.mast-fact { display: flex; flex-wrap: wrap; align-items: center; gap: .5rem .65rem; margin: 1.4rem 0 0;
             font-family: var(--dd-display); font-weight: 700; font-size: 1.25rem; line-height: 1.3; font-stretch: 104%; color: var(--dd-ink); }
.mast-go { margin: 1.6rem 0 0; }
.btn-primary { display: inline-flex; align-items: center; gap: .5rem; min-height: 52px; padding: 0 1.4rem; border-radius: 10px;
               background: var(--dd-green); color: #fff !important; font-family: var(--dd-body); font-weight: 700; font-size: 1.0625rem; line-height: 1; text-decoration: none !important; }
.btn-primary, .btn-primary:visited { color: var(--dd-on-green) !important; }
.btn-primary::after { content: ""; width: 1.05em; height: 1.05em; background: currentColor;
  -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5 12h14M13 6l6 6-6 6'/%3E%3C/svg%3E") center / contain no-repeat;
  mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5 12h14M13 6l6 6-6 6'/%3E%3C/svg%3E") center / contain no-repeat; }
.mast-cov { margin: 1.4rem 0 0; max-width: 66ch; font-size: 1rem; color: var(--dd-band-muted); }
.hook .mast-cov strong { color: var(--dd-band-ink); }

/* How it works: a ruled list, not tiles. */
.how { display: grid; grid-template-columns: 1fr; gap: 0; margin: 2.6rem 0 0; }
.how li { flex-direction: row; align-items: center; gap: .9rem; min-height: 56px; padding: .9rem 0; border-radius: 0; background: none !important;
          border-top: 1px solid var(--dd-border); font-weight: 600; font-size: 1.0625rem; color: var(--dd-ink); }
.how li:last-child { border-bottom: 1px solid var(--dd-border); }
.how li span { display: grid; place-items: center; flex: none; width: 2.25rem; height: 2.25rem; border-radius: 8px;
               box-shadow: inset 0 0 0 1.5px var(--dd-green); color: var(--dd-green) !important; font-family: var(--dd-display); font-weight: 800; font-size: 1.2rem; line-height: 1; letter-spacing: 0; }
@media (min-width: 768px) {
  .how { grid-template-columns: repeat(3, minmax(0, 1fr)); border-top: 1px solid var(--dd-border); border-bottom: 1px solid var(--dd-border); }
  .how li, .how li:last-child { border: 0; padding: 1rem 1.1rem; }
  .how li:first-child { padding-left: 0; }
  .how li + li { border-left: 1px solid var(--dd-border); }
}

/* Before/after: stamps for the tags, a white handle, no captions under it. */
.ba-h { font-family: var(--dd-display); font-weight: 700; font-size: clamp(1.7rem, 5vw, 2.35rem); line-height: 1.1; font-stretch: 108%; letter-spacing: -.015em; }
.ba-stage { border-radius: 14px; }
.ba-tag { border-radius: 6px; font-family: var(--dd-body); font-weight: 700; font-size: .875rem; line-height: 1; padding: .45rem .7rem; box-shadow: none !important; }
.ba-tag-after { background: var(--dd-sign-fill); color: #fff !important; }
.ba-tag-before { background: #14181F; color: #F6F3EC !important; }
.ba-handle { width: 2px; margin-left: -1px; background: #fff; box-shadow: 0 0 0 1px rgba(20, 24, 31, .4); }
.ba-handle::after { content: none; }
.ba-handle svg { position: absolute; top: 50%; left: 50%; width: 48px; height: 48px; margin: -24px 0 0 -24px; padding: 12px; box-sizing: border-box;
                 border-radius: 50%; background: #fff; color: #14181F; box-shadow: inset 0 0 0 1.5px #14181F, 0 2px 8px rgba(20, 24, 31, .25); }

/* The towns band: one big number from the app's data, then a ruled list of verified areas. */
.hook { padding: 3rem 0 2.8rem; }
.hook .eyebrow { color: var(--dd-band-muted); }
.hook-top { display: grid; gap: 1.2rem; align-items: end; }
.hook-line { font-family: var(--dd-display); font-weight: 700; font-size: clamp(1.7rem, 5vw, 2.35rem); line-height: 1.1; font-stretch: 108%; letter-spacing: -.015em; color: var(--dd-band-ink); }
.hook-count p { margin: 0; color: var(--dd-buff) !important; font-family: var(--dd-body); font-weight: 600; font-size: 1.05rem; line-height: 1.2; }
.hook .hook-count p.hook-num { font-family: var(--dd-display); font-weight: 800; font-size: clamp(5rem, 22vw, 10rem); line-height: .9;
  font-stretch: 125%; letter-spacing: -.02em; }
@media (min-width: 768px) { .hook-top { grid-template-columns: 7fr 5fr; } .hook-count { text-align: right; } }
.hook-areas { display: block; margin-top: 2rem; border-top: 1px solid rgba(246, 243, 236, .18); }
.hook-areas p, .hook-areas p + p { display: flex; flex-direction: row; align-items: baseline; justify-content: space-between; gap: .5rem 1rem;
  min-height: 0; padding: .85rem 0; border-radius: 0; background: none !important; border-bottom: 1px solid rgba(246, 243, 236, .18);
  font-family: var(--dd-display); font-weight: 600; font-size: 1.25rem; line-height: 1.25; letter-spacing: 0; text-align: left; }
.hook-areas p, .hook-areas p span { color: var(--dd-band-ink) !important; }
.hook-areas p small { color: var(--dd-buff) !important; font-family: var(--dd-body); font-weight: 600; font-size: 1rem; line-height: 1.2; opacity: 1; text-align: right; }

/* Steps: a hairline, a blue numbered square, a strong heading. */
.step { margin-top: 3.5rem; padding-top: 3.5rem; border-top: 1px solid var(--dd-border); }
.step-n { display: inline-grid; place-items: center; width: 2rem; height: 2rem; border-radius: 6px; background: var(--dd-green) !important;
          color: #fff; font-family: var(--dd-display); font-weight: 800; font-size: 1rem; line-height: 1; }
.dark .step-n { background: var(--dd-sign-fill) !important; box-shadow: inset 0 0 0 1.5px #8CCFA5; }
.step-h .eyebrow { gap: .6rem; }
.step-h h2 { font-family: var(--dd-display); font-weight: 700; font-size: clamp(1.7rem, 5vw, 2.35rem); line-height: 1.1; font-stretch: 108%; letter-spacing: -.015em; margin-top: .7rem; }
.step-sub { font-size: 1.0625rem; }
#about h3, #about h4, .photo-h, .phone-mast h1 { font-family: var(--dd-display); font-weight: 700; }
.phone-mast h1 { font-stretch: 108%; }

/* One button pair: trip green primary, ink-outlined secondary, plus plain text links. */
button.primary { border-radius: 10px !important; min-height: 52px; padding-left: 1.4rem !important; }
button.primary:not(.dd-busy)::after {
  -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5 12h14M13 6l6 6-6 6'/%3E%3C/svg%3E") center / contain no-repeat;
  mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5 12h14M13 6l6 6-6 6'/%3E%3C/svg%3E") center / contain no-repeat; }
.secondary-actions button:first-child, .compare-box button, #add-typed-btn, .add-row button {
  border: 1.5px solid var(--dd-ink) !important; border-radius: 10px !important; min-height: 48px; }
.compare-box button { border-radius: 10px !important; }
@media (hover: hover) and (pointer: fine) {
  button.primary, .btn-primary, .secondary-actions button, .compare-box button, .add-row button {
    transition: background-color 150ms var(--dd-ease), transform 150ms var(--dd-ease); }
  button.primary:hover, .btn-primary:hover { transform: translateY(-1px); }
  .btn-primary:hover { background: var(--dd-green-hover); }
  button.primary:hover::after, .btn-primary:hover::after { transform: translateX(5px); transition: transform 150ms var(--dd-ease); }
  button.primary:active, .btn-primary:active { transform: translateY(1px) scale(.985); transition-duration: 90ms; }
  .secondary-actions button:active, .compare-box button:active, .add-row button:active { transform: scale(.97); }
  .secondary-actions button:last-child:hover { text-decoration-thickness: 2px; }
  .ba-stage:hover .ba-handle svg { transform: scale(1.06); transition: transform 150ms var(--dd-ease); }
}

/* Stamps: one shape for every status, always a word and an icon. */
.chip, .tag { border-radius: 6px; font-size: .875rem; font-weight: 700; letter-spacing: .01em; padding: .3rem .65rem .3rem .5rem; border-width: 1.5px; }
.chip-ok { background: var(--dd-sign-fill); border-color: var(--dd-sign-fill); color: #fff; }
.dark .chip-ok { box-shadow: inset 0 0 0 1.5px #8CCFA5; }
.chip-dir { border-style: dashed; border-color: var(--dd-info-edge); }
.tag-ask { background: var(--dd-ask-soft); }
.status-ok { color: var(--dd-green); }

/* Item rows: one card each; rows that need an answer get the check-first rule. */
.item-row:not(.item-row .item-row) { border: 1px solid var(--dd-border) !important; border-radius: 14px !important; background: var(--dd-surface) !important;
  padding: .4rem 1rem .2rem !important; margin-top: .75rem; }
.item-row:not(.item-row .item-row):has(.tag-ask) { background: var(--dd-ask-soft) !important; border-left: 4px solid var(--dd-ask-edge) !important; }
.item-row:not(.item-row .item-row):has(.tag-off) { border-left: 4px solid var(--dd-line) !important; }
.item-row:has(.tag-ask) .block:not(.item-hint), .item-row:has(.tag-off) .block:not(.item-hint),
.item-row:has(.tag-ask) .item-hint .html-container, .item-row:has(.tag-off) .item-hint .html-container { padding-left: 0 !important; padding-right: 0 !important; }
.item-name { font-size: 1.0625rem; }

/* Quick picks and the follow-up question: secondary shape; selected is blue with a check. */
.quick-pick label, .detail-q label { border: 1.5px solid var(--dd-line) !important; border-radius: 10px !important; font-weight: 600 !important; }
.quick-pick label:has(input:checked), .quick-pick label.selected, .detail-q label:has(input:checked) {
  background: var(--dd-green) !important; border-color: var(--dd-green) !important; color: var(--dd-on-green) !important; }
.quick-pick label:has(input:checked) span, .quick-pick label.selected span, .detail-q label:has(input:checked) span { color: var(--dd-on-green) !important; }
.quick-pick label:has(input:checked)::before, .quick-pick label.selected::before, .detail-q label:has(input:checked)::before {
  content: ""; width: 1em; height: 1em; margin-right: .4em; flex: none; background: currentColor;
  -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.6' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m5 12.5 4.5 4.5L19 7.5'/%3E%3C/svg%3E") center / contain no-repeat;
  mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.6' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m5 12.5 4.5 4.5L19 7.5'/%3E%3C/svg%3E") center / contain no-repeat; }
.review-ok { border-left: 4px solid var(--dd-green); border-radius: 10px; }
.review-ok .ic { color: var(--dd-green); }
.review-ask, .field-error { border-left: 4px solid var(--dd-ask-edge); border-radius: 10px; }

/* Step 4: a trip green notice on top, then the plan in one white card at reading size. */
.sign { background: var(--dd-sign-fill); border-radius: 16px; padding: 1.5rem; box-shadow: var(--dd-shadow); }
.dark .sign:not(.sign-svc):not(.sign-dir) { box-shadow: inset 0 0 0 1.5px #8CCFA5; }
.sign .trip-where, .sign .trip-day { color: var(--dd-sign-sub); font-family: var(--dd-body); font-weight: 600; font-size: 1rem; line-height: 1.3; }
#plan .sign h2 { font-family: var(--dd-display); font-weight: 800; font-size: clamp(2rem, 7vw, 3rem); line-height: 1.04; font-stretch: 108%; letter-spacing: -.02em; }
.sign .when, .sign .coverage { font-size: 1.125rem; }
.meter i { background: var(--dd-buff); }
.sign-svc, .sign-dir, .dark .sign.sign-svc, .dark .sign.sign-dir { background: var(--dd-info-soft); box-shadow: none; border: 1.5px dashed var(--dd-info-edge); }
.sign-svc .meter i { background: var(--dd-green); }
#plan .sign.sign-svc .meter i.off { box-shadow: inset 0 0 0 1.5px var(--dd-green); }
#plan { font-size: 1.125rem; }
#plan li, #plan .addr { font-size: 1.0625rem; }
.trip > .stops, .trip > .fold, .trip > .not-today, .trip > .check-first, .trip > .home, .trip > .directory { max-width: 62ch; }
.stops { margin: 1.25rem 0 0; padding: 1.25rem 1.25rem .5rem; background: var(--dd-surface); border: 1px solid var(--dd-border); border-radius: 16px; }
.stop { grid-template-columns: 2.25rem minmax(0, 1fr); column-gap: 1rem; }
.stop::before { left: calc(1.125rem - 1px); top: 2.45rem; }
.stop-mark { width: 2.25rem; height: 2.25rem; border-radius: 8px; background: var(--dd-sign-fill); font-family: var(--dd-display); font-weight: 800; font-size: 1.1rem; line-height: 1; }
.dark .stop-mark { box-shadow: inset 0 0 0 1.5px #8CCFA5; }
.trip:has(.sign-svc) .stop-mark { background: var(--dd-info-soft); color: var(--dd-info-text); box-shadow: none; border: 1.5px dashed var(--dd-info-edge); }
.stop-num { color: var(--dd-green); font-size: .9375rem; }
#plan .stop h3 { font-family: var(--dd-display); font-weight: 700; font-size: 1.375rem; line-height: 1.25; font-stretch: 104%; }
.visit-time { display: block; font-size: 1.1875rem; margin: .15rem 0 .1rem; }
#plan ul.before li { font-size: 1.0625rem; color: var(--dd-ink); }
#plan .stop h4, #plan .fold h4 { font-family: var(--dd-body); font-weight: 700; font-size: 1.0625rem; line-height: 1.3; }
.directions { color: var(--dd-green); }
.meta, .sources, .fold-n, .cty-date, .visit-label, .bring .why { font-size: .9375rem; }
#plan .schedule-notes li { font-size: .9375rem; }
.fold summary { min-height: 48px; }
.tick input { width: 1.5rem; height: 1.5rem; border-radius: 6px !important; }
.tick { min-height: 44px; align-items: flex-start; }
.not-today, .check-first, .needs-more { border-radius: 14px; border-left: 4px solid var(--dd-ask-edge); box-shadow: inset 0 0 0 1.5px var(--dd-ask-edge); }
.directory, .county { border-radius: 14px; border: 1.5px dashed var(--dd-info-edge); background: var(--dd-info-soft); }
.visit-warn.county-only { border-left: 1.5px dashed var(--dd-info-edge); }
#plan .not-today h3, #plan .check-first h3, #plan .home h3, #plan .directory h3, .compare h3, #plan .needs-more h2 { font-weight: 700; font-stretch: 104%; }

/* Same pile, two towns: an ink header card, two plain columns. */
.hook-sm { border-radius: 14px; }
.hook-sm .hook-line { color: var(--dd-buff); }
.hook-sm .hook-line .ic { stroke: var(--dd-buff); }
.cmp-col { padding: 1rem; background: var(--dd-surface); border: 1px solid var(--dd-border); border-radius: 14px; }
.cmp-town { padding: 0 0 .55rem; border-radius: 0; background: none; color: var(--dd-ink); border-bottom: 1.5px solid var(--dd-ink);
            font-family: var(--dd-display); font-weight: 700; font-size: 1.25rem; line-height: 1.25; }
.cmp-flag { border-radius: 6px; background: var(--dd-buff); color: #14181F !important; font-family: var(--dd-body); font-weight: 700; font-size: .875rem; line-height: 1.3; }
.cmp-big { font-family: var(--dd-display); font-weight: 800; font-size: 2.25rem; line-height: 1.05; letter-spacing: -.02em; }
.cmp-col li span { color: var(--dd-green); }

/* Footer: the ink band once more, with the one credit line. */
.foot { color: var(--dd-band-muted); font-size: 1rem; }
.foot strong { font-family: var(--dd-display); font-weight: 700; font-size: 1.5rem; line-height: 1.2; font-stretch: 108%; letter-spacing: -.01em; color: var(--dd-band-ink); }
.foot small { display: block; margin-top: .9rem; font-size: .9375rem; }
.skip { border-radius: 6px; background: var(--dd-sign-fill); color: #fff !important; box-shadow: none; }

@media (max-width: 560px) {
  .mast-hero { padding-top: 2rem; }
  .mast-pill a:not(:first-of-type) { display: inline-flex; }
  .mast-links a + a { display: none !important; }
  .btn-primary { display: flex; justify-content: center; width: 100%; }
  .step { margin-top: 3rem; padding-top: 3rem; }
  .stops { padding: 1rem .9rem .4rem; }
  .hook-areas p, .hook-areas p + p { font-size: 1.1rem; }
  .how li { padding: .8rem 0; }
}
@media (prefers-reduced-motion: reduce) {
  button.primary, .btn-primary, .ba-handle svg, button.primary::after, .btn-primary::after { transition: none !important; transform: none !important; }
}
@media print {
  .mast, .hook, .step:not(#trip-step), #about, .foot, .compare-box { display: none !important; }
  .stops, .sign { box-shadow: none !important; border: 1px solid #000 !important; }
  .stop { break-inside: avoid; }
  #plan a[href^="http"]::after { content: " (" attr(href) ")"; font-size: .8em; }
}
@media (forced-colors: active) { .how li span, .step-n, .stops, .cmp-col { border: 1.5px solid CanvasText; } }
/* Review fixes (2026-12-14) */
button.icon.selected, button.icon.dd-qr { color: var(--dd-green) !important; }
#plan .sign.sign-svc, #plan .sign.sign-dir { background: var(--dd-info-soft) !important; box-shadow: none !important; border: 1.5px dashed var(--dd-info-edge); color: var(--dd-ink); }
.hook.hook-sm { padding: 1.25rem 1.5rem; }
.trip > .stops, .trip > .fold, .trip > .not-today, .trip > .check-first, .trip > .home, .trip > .directory { max-width: none; }
.stop > div { max-width: 62ch; }
#trip-step button.sm { min-height: 48px; padding: 0 1.2rem !important; font-size: 1.0625rem !important; border: 1.5px solid var(--dd-ink) !important; border-radius: 10px !important; }
.cmp-col li span, .cty-small { font-size: .9375rem; }
.foot small, .foot { color: var(--dd-band-muted) !important; }
.foot strong { color: var(--dd-band-ink) !important; }
.ba-handle svg, .ba-handle svg path { stroke: #14181F !important; color: #14181F !important; }
.chip-dir::before { content: ""; width: 1em; height: 1em; flex: none; background: currentColor;
  -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round'%3E%3Ccircle cx='12' cy='12' r='9'/%3E%3Cpath d='M12 11v5.5M12 7.7v.2'/%3E%3C/svg%3E") center / contain no-repeat;
  mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round'%3E%3Ccircle cx='12' cy='12' r='9'/%3E%3Cpath d='M12 11v5.5M12 7.7v.2'/%3E%3C/svg%3E") center / contain no-repeat; }
.chip-dir:has(svg)::before { content: none; }
@media (max-width: 560px) { .mast-links a + a, .mast-pill a:not(:first-of-type) { display: inline-flex !important; } .mast-pill a { padding: 0 .45rem; } }
@media print { #plan details { display: block; } #plan a[href^="http"] { overflow-wrap: anywhere; }
  #plan .directions { display: block !important; } #plan .directions a { display: inline !important; }
  #plan a[href*="google.com/maps"]::after { content: none !important; } }  /* the street address is already printed */
.cmp-grid { scroll-margin-top: 12px; }
/* The web fonts wrap the opening text onto one more line than the stand-in font does. Keep that line's room from the
   start, so nothing below moves when they arrive (widths measured). */
.mast-lede { min-height: calc(4 * 1.5em); }
@media (max-width: 398px) { .mast-lede { min-height: calc(5 * 1.5em); } }
@media (max-width: 391px) { .mast h1 { min-height: calc(3 * 1.02em); } }
/* ==== Motion (2026-12-14): docs/redesign/motion-spec.md ==== */
/* The finished page is what this CSS draws. static/motion.js only plays the way there. */
:root { --m-move: cubic-bezier(.76, 0, .24, 1); }
/* Hero picture: a row of items, the route line and a pin. Its space is reserved here, so nothing shifts. */
.mast-hero { position: relative; isolation: isolate; }
.mast-stage { position: relative; z-index: -1; pointer-events: none; height: 200px; max-width: 480px; margin-top: 24px; }
.mast-stage svg { display: block; width: 100%; height: 100%; overflow: visible; }
.st-route { position: absolute; inset: 0; }
.st-route path { fill: none; stroke: var(--dd-green); stroke-width: 4; stroke-linecap: round; vector-effect: non-scaling-stroke; }
.mast-stage .st-route-w { display: none; }
.st-item { position: absolute; width: 56px; height: 56px; margin-left: -28px; top: 117px; }
.st-laptop { left: 13%; } .st-bag { left: 32%; } .st-paint { left: 51%; } .st-towels { left: 70%; }
.st-item svg * { stroke: var(--dd-ink); stroke-width: 3; stroke-linejoin: round; stroke-linecap: round; }
.st-item .a { fill: var(--dd-surface); } .st-item .b { fill: var(--dd-green-soft); }
.st-item .c { fill: var(--dd-buff); } .st-item .d { fill: var(--dd-ask-soft); } .st-item .n { fill: none; }
.st-pin { position: absolute; left: 90%; top: 96px; width: 58px; height: 80px; margin-left: -29px; transform-origin: 50% 100%; }
.st-pin .p { fill: var(--dd-sign-fill); stroke: var(--dd-green); stroke-width: 3; }
.st-pin .st-check { fill: none; stroke: #fff; stroke-width: 7; stroke-linecap: round; stroke-linejoin: round; }
.st-ring { position: absolute; left: 90%; top: 176px; width: 64px; height: 20px; margin: -10px 0 0 -32px; border: 3px solid var(--dd-green); border-radius: 50%; opacity: 0; }
@media (min-width: 900px) {  /* the column is always 812px here, so pixel places are safe */
  .mast-hero { padding-bottom: 132px; }
  .mast-stage { position: absolute; left: 0; right: 0; bottom: 0; height: 400px; max-width: none; margin: 0; }
  .mast-stage .st-route-w { display: block; } .mast-stage .st-route-n { display: none; }
  .st-item { width: 76px; height: 76px; margin-left: -38px; top: 278px; }
  .st-laptop { left: 230px; } .st-bag { left: 340px; } .st-paint { left: 450px; } .st-towels { left: 560px; }
  .st-pin { left: 716px; top: 130px; width: 80px; height: 110px; margin-left: -40px; }
  .st-ring { left: 716px; top: 240px; }
}
/* motion.js adds m-armed only once GSAP is ready, and takes it off again within 3 seconds whatever happens. */
html.m-armed .mast [data-enter], html.m-armed .mast-stage { opacity: 0; }
.w-mask { display: inline-block; clip-path: inset(-.06em -.1em -.2em); }
.w { display: inline-block; }
.w-mask, .w, .hook-num .d, .hook-num .d span { color: inherit !important; }  /* not the prose colour */
.chip-ok .ic * { color: #fff !important; }  /* Gradio's prose colour painted this check dark on blue */

/* How list: the line passes 1, 2, 3. --p is the scroll progress; without the script it stays 0. */
.how { position: relative; }
.how::before { content: ""; position: absolute; background: var(--dd-green); pointer-events: none;
  left: calc(1.125rem - 1.5px); top: 28px; bottom: 28px; width: 3px; transform: scaleY(var(--p, 0)); transform-origin: 50% 0; }
.how li span { position: relative; isolation: isolate; background: var(--dd-paper); }
.how li span::before { content: ""; position: absolute; inset: 0; z-index: -1; border-radius: inherit; background: var(--dd-green);
  transform: scale(0); transition: transform 240ms var(--dd-ease); }
.how li.on span::before { transform: none; }
.how li.on span { color: var(--dd-on-green) !important; }
@media (min-width: 768px) { .how::before { left: 0; right: 0; top: -2px; bottom: auto; width: auto; height: 3px;
  transform: scaleX(var(--p, 0)); transform-origin: 0 50%; } }

/* Before/after: the handle rides a transform instead of "left". */
.ba-handle { left: 0; width: 100%; margin: 0; background: none; box-shadow: none; transform: translateX(var(--pos)); }
.ba-handle::before { content: ""; position: absolute; top: 0; bottom: 0; left: -1px; width: 2px; background: #fff; box-shadow: 0 0 0 1px rgba(20, 24, 31, .4); }
.ba-handle svg { left: 0; }

/* Ink band: the two lines read as one hook; the number's digits can roll. */
.hook-top .hook-line { display: block; margin-top: .15em; }
.hook-top .eyebrow { font-family: var(--dd-display); font-weight: 700; font-size: clamp(1.7rem, 5vw, 2.35rem); line-height: 1.1; font-stretch: 108%; letter-spacing: -.015em; }
.hook-num .d { display: inline-block; position: relative; clip-path: inset(0); }
.hook-num .d::after { content: attr(data-reel); position: absolute; left: 0; top: 0; white-space: pre; transform: translateY(var(--y, 0%)); }

/* Steps: a short piece of the route line sits on each step's top hairline. */
.step-h { position: relative; }
.step-h::before { content: ""; position: absolute; left: 0; top: calc(-3.5rem - 2px); width: 4rem; height: 3px; background: var(--dd-green); transform-origin: 0 50%; }
@media (max-width: 560px) { .step-h::before { top: calc(-3rem - 2px); } }
@keyframes m-check { from { clip-path: inset(0 100% 0 0); } to { clip-path: inset(0); } }
.quick-pick label:has(input:checked)::before, .detail-q label:has(input:checked)::before { animation: m-check 120ms var(--dd-ease); }

/* Trip plan: the line draws from stop to stop as you scroll. A browser without scroll timelines shows it whole. */
.stop { view-timeline: --dd-stop block; }
.stop:not(:last-child)::after { content: ""; position: absolute; left: calc(1.125rem - 1.5px); top: 2.45rem; bottom: .2rem; width: 3px;
  background: var(--dd-green); transform-origin: 50% 0; }
.trip:has(.sign-svc) .stop:not(:last-child)::after { background: var(--dd-info-edge); }
@keyframes m-draw { from { transform: scaleY(0); } }
@media (prefers-reduced-motion: no-preference) {
  .stop:not(:last-child)::after { animation: m-draw linear both; animation-timeline: --dd-stop;
    animation-range: cover 40vh cover calc(100% - 60vh); }
}

@media (prefers-reduced-motion: reduce) {
  .stop::after, .how li span::before, .quick-pick label::before, .detail-q label::before { animation: none !important; transition: none !important; }
  .secondary-actions button, .compare-box button, .add-row button { transition: none !important; transform: none !important; }
}
@media print { .mast-stage { display: none !important; } }
@media (forced-colors: active) {
  .mast-stage { display: none; } .mast-hero { padding-bottom: 0; }
  .ba-handle { background: none; } .ba-handle::before { background: CanvasText; }
}

/* ==== Green, square, pictures (2026-12-14): the user's notes on the prototype ==== */
/* Big boxes have square corners; buttons, chips, inputs and number marks inside them keep their rounding. */
.item-row:not(.item-row .item-row) { border-radius: 0 !important; }
#photo, #phone-cam { border-radius: 0 !important; }
.sign, .sign-svc, .sign-dir, .stops, .not-today, .check-first, .needs-more, .directory, .county, .hook-sm, .cmp-col, .ba-stage,
.review-ok, .review-ask, .field-error, .review, .visit-warn, .cty-wait, .phone-card, .empty, .waiting { border-radius: 0; }
/* How it works: each step has its own picture under the words. */
.how li { flex-wrap: wrap; align-content: flex-start; }
.how li img { flex: 0 0 calc(100% - 3.15rem); width: calc(100% - 3.15rem); margin: .3rem 0 .4rem 3.15rem; height: auto; aspect-ratio: 4 / 3; object-fit: cover; }
@media (min-width: 768px) {
  .how li { flex-wrap: nowrap; display: grid; grid-template-columns: auto 1fr; grid-template-rows: minmax(3rem, auto) auto; }
  .how li img { grid-column: 1 / -1; width: 100%; margin: .5rem 0 .3rem; }
  .how { column-gap: 1.25rem; } .how li, .how li:last-child, .how li:first-child { padding: 1rem 0; } .how li + li { border-left: 0; }
}
.sign:not(.sign-svc):not(.sign-dir) .sign-ctx .ic * { stroke: var(--dd-sign-sub) !important; }
/* One link, every stop. */
.route-go { margin: 1.25rem 0 0; }
.route-go p { margin: .6rem 0 0; max-width: 62ch; color: var(--dd-muted); font-size: 1rem; line-height: 1.5; }
/* The plan reads at arm's length: bigger text, more air, one thing per line. */
#plan .trip p, #plan .trip li, #plan .tick { font-size: 1.125rem; line-height: 1.5; }
#plan .trip .stop-num, #plan .trip .visit-label, #plan .trip .why, #plan .trip .meta, #plan .trip .sources, #plan .trip .kind { font-size: 1rem; }
#plan .trip h3 { font-size: 1.5rem; line-height: 1.2; }
#plan .trip h4 { font-size: 1.125rem; }
#plan .trip .visit-time { font-size: 1.3125rem; line-height: 1.4; }
#plan .trip .addr { margin: .8rem 0 0; }
#plan .trip .sign .when, #plan .trip .sign .coverage { font-size: 1.1875rem; }
.when-list { display: grid; grid-template-columns: repeat(auto-fit, minmax(14rem, max-content)); gap: .1rem 2rem; margin-top: .3rem; font-size: 1.25rem; }
#plan .trip .when-list span { color: inherit !important; }
@media (max-width: 640px) { #plan .trip .visit-time { font-size: 1.125rem; text-wrap: balance; } }
.before li { margin: .3rem 0; }
.more h4 { margin: 1rem 0 .2rem; }
.more summary h4 { margin: 0; }
/* Optional street address: looks like the boxes around it. */
#address-row { align-items: flex-end; gap: .75rem; }
.addr label { display: block; font-weight: 700; font-size: 1.0625rem; color: var(--dd-ink); }
.addr label span { font-weight: 400; color: var(--dd-muted); }
.addr p { margin: .15rem 0 .4rem; color: var(--dd-muted); font-size: 1rem; line-height: 1.45; }
.addr input { width: 100%; box-sizing: border-box; min-height: 48px; padding: .6rem .8rem; border: 1.5px solid var(--dd-line); border-radius: 10px;
  background: var(--dd-surface); color: var(--dd-ink); font: 400 1.0625rem/1.4 var(--dd-body); }
.addr input::placeholder { color: var(--dd-muted); opacity: 1; }
.addr input:focus-visible { outline: 3px solid var(--dd-focus); outline-offset: 2px; }
#address-btn { flex: 0 0 auto; min-height: 48px; border-radius: 10px; }
@media (max-width: 640px) {
  #address-row { flex-direction: column; align-items: stretch; }
  #address-row > * { width: 100%; flex: 0 0 auto; }
}
/* Towns band: one square per verified town. */
.hook-areas p { flex-wrap: wrap; }
.sq { --u: 14px; display: block; flex: none; width: calc(var(--n) * var(--u) - 4px); height: calc(var(--u) - 4px);
  background: repeating-linear-gradient(90deg, var(--dd-buff) 0 calc(var(--u) - 4px), transparent calc(var(--u) - 4px) var(--u)); }
.hook-areas .sq { margin-right: auto; }
.sq-key { display: flex; align-items: center; gap: .6rem; margin: 1rem 0 0; color: var(--dd-band-muted) !important; font-size: 1rem; }
@media (min-width: 768px) { .hook-areas p, .hook-areas p + p { display: grid; grid-template-columns: 12.2rem 1fr auto; align-items: center; } .sq { --u: 13px; }
  .hook-areas p small { text-align: left; white-space: nowrap; } .hook-areas .sq { width: calc(35 * var(--u) - 4px); background-size: calc(var(--n) * var(--u) - 4px) 100%; background-repeat: no-repeat; } }
@media (max-width: 560px) { .sq { --u: 9px; } .sq-key .sq { --u: 12px; } }
/* A wide picture of where the trip happens closes the page. */
.town-pic { width: 100vw; margin: 4rem 0 0 calc(50% - 50vw); }
.town-pic img { display: block; width: 100%; height: clamp(220px, 34vw, 460px); object-fit: cover; object-position: 60% 60%; }
.town-pic + .foot { margin-top: 0; }
@media print { .how img, .town-pic { display: none; } }
"""

def town_names():
    """Every town the address box may pass on, in plain lower case: "old bridge township" and "old bridge"."""
    names = set()
    for row in pl.TOWNS.values():
        full = " ".join(re.sub(r"[^a-z0-9 ]", " ", row["town"].lower()).split())
        base, _, kind = full.rpartition(" ")
        names |= {full, base} if kind in pl.TYPES + ("ccd",) and base else {full}
    return sorted(names)


def address_states():
    """The states in the lookup, for the address box: abbreviations and names it strips from a typed address."""
    return {s.lower(): pl.STATE_NAMES[s].lower() for s in LOOKUP_STATES}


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

  // Carry the page to an element instead of jumping: it speeds up, slows down, then the step's number pulses where you
  // land. The goal is measured every frame, so rows still arriving can't throw it off. Scrolling or a key takes over.
  let trip = 0, stopGlide = null;
  window.ddGlide = (el, block, then) => {
    if (stopGlide) stopGlide();  // a new glide replaces the old one, and its listeners
    const me = ++trip, root = document.scrollingElement;
    const goal = () => {
      const box = el.getBoundingClientRect();
      const gap = block === 'center' ? Math.max(0, (innerHeight - box.height) / 2) : parseFloat(getComputedStyle(el).scrollMarginTop) || 0;
      return Math.max(0, Math.min(box.top + scrollY - gap, root.scrollHeight - innerHeight));
    };
    const land = () => {
      const mark = el.querySelector('.step-n') || (el.closest('.step') || el).querySelector('.step-n');
      if (mark && !calm.matches) mark.animate([{transform: 'scale(1)', boxShadow: '0 0 0 0 var(--dd-green)'},
        {transform: 'scale(1.22)', offset: .35}, {transform: 'scale(1)', boxShadow: '0 0 0 14px transparent'}], {duration: 620, easing: 'ease-out'});
      if (then) then();
    };
    if (calm.matches || document.hidden) { scrollTo({top: goal(), behavior: 'instant'}); land(); return; }
    const from = scrollY, ms = Math.min(1200, 560 + Math.abs(goal() - from) * .16);
    let start = null;
    const quit = (e) => {
      ['wheel', 'touchstart', 'keydown'].forEach((name) => removeEventListener(name, quit, true));
      if (me !== trip) return;
      trip++;
      stopGlide = null;
      if (e && e.type === 'keydown') { scrollTo({top: goal(), behavior: 'instant'}); land(); }
    };
    ['wheel', 'touchstart', 'keydown'].forEach((name) => addEventListener(name, quit, {capture: true, passive: true}));
    stopGlide = quit;
    const step = (now) => {
      if (me !== trip) return;
      start = start === null ? now : start;
      const t = Math.min(1, (now - start) / ms), ease = t < .5 ? 4 * t * t * t : 1 - Math.pow(2 - 2 * t, 3) / 2;
      scrollTo({top: from + (goal() - from) * ease, behavior: 'instant'});
      if (t < 1) requestAnimationFrame(step); else { quit(); land(); }
    };
    requestAnimationFrame(step);
  };

  // The optional street address never leaves this page for OneTrip. ddPlace gives the app only a New Jersey ZIP code or
  // a town name from this list, never other words from the box ('' when it finds neither); the directions links get
  // the full address at the moment they are opened.
  const TOWN_NAMES = new Set(__TOWN_NAMES__);
  const STATES = __STATES__;                       // {"nj": "new jersey", ...}: the states the town box covers
  const ZIP_START = new RegExp('\\\\b(?:' + __ZIP_STARTS__.join('|') + ')\\\\d{3}(?=(-\\\\d{4})?(?![\\\\w-]))', 'g');
  const STATE_WORDS = new RegExp('\\\\b(' + [...Object.keys(STATES), ...Object.values(STATES), 'n j', 'usa'].join('|') + ')\\\\b', 'g');
  const address = () => ((document.getElementById('dd-address') || {}).value || '').trim();
  window.ddPlace = () => {
    const text = address();
    if (!text) return null;
    const zips = [...text.matchAll(ZIP_START)]
      .filter((m) => m.index > 0 || /^\\d{5}(-\\d{4})?\\s*(,|$)/.test(text));  // otherwise a number at the start is the house
    if (zips.length) return zips[zips.length - 1][0];
    const towns = text.split(',').map((x) => x.toLowerCase().replace(/[^a-z0-9 ]/g, ' ').replace(STATE_WORDS, ' ')
      .replace(/\\btwp\\b/g, 'township').replace(/\\bboro\\b/g, 'borough').replace(/\\s+/g, ' ').trim()).filter((x) => TOWN_NAMES.has(x));
    return towns.length ? towns[towns.length - 1] : '';
  };
  const addStart = (e) => {
    const a = e.target.closest && e.target.closest('a[href^="https://www.google.com/maps/dir/"]');
    if (!a) return;
    const url = new URL(a.href), text = address(), place = window.ddPlace();
    const label = ((document.querySelector('#town input') || {}).value || '').split(',').map((x) => x.trim());
    const town = label[0], st = /^[A-Z]{2}$/.test(label[label.length - 1] || '') ? label[label.length - 1] : 'NJ';
    const named = new RegExp('\\\\b(' + st + '|' + (STATES[st.toLowerCase()] || st) + ')\\\\b', 'i');
    const full = !text ? '' : !place && town ? `${text}, ${town}, ${st}` : named.test(text) ? text : `${text}, ${st}`;
    if (full) url.searchParams.set('origin', full); else url.searchParams.delete('origin');
    a.href = url.href;
  };
  ['pointerdown', 'click', 'auxclick'].forEach((name) => document.addEventListener(name, addStart, true));
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && e.target.id === 'dd-address') { e.preventDefault(); document.getElementById('address-btn').click(); }
  });

  // After a step appears (item rows), bring its heading into view and put focus there, so the next
  // Tab continues from that step. Does nothing when there are no rows to look at.
  window.ddGo = (selector) => {
    const step = document.querySelector(selector);
    if (!step || !step.querySelector(ROWS)) return;
    const head = step.querySelector('.step-h'), title = head && head.querySelector('h2');
    if (!head) return;
    window.ddGlide(head, 'start');
    if (title) { title.setAttribute('tabindex', '-1'); title.focus({preventScroll: true}); }
  };

  // Bring something that just changed into view and put focus on its heading.
  window.ddShow = (selector) => {
    const el = document.querySelector(selector);
    if (!el) return;
    window.ddGlide(el, 'start');
    const title = el.querySelector('h2');
    if (title) { title.setAttribute('tabindex', '-1'); title.focus({preventScroll: true}); }
  };

  // On a phone the two towns stack, so after Compare bring both names and stop counts onto one screen.
  window.ddCompare = () => {
    const grid = document.querySelector('#compare-result .cmp-grid'), cols = grid ? grid.querySelectorAll('.cmp-col') : [];
    if (cols.length > 1 && cols[0].offsetLeft === cols[1].offsetLeft) window.ddGlide(grid, 'start');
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
  // The skip link, the nav links and the hero button move within the page instead, and put focus where they point.
  document.addEventListener('click', (e) => {
    const a = e.target.closest && e.target.closest('a.skip, .mast-pill a, .mast-go a');
    if (!a) return;
    const id = (a.getAttribute('href') || '').replace('#', '');
    const target = id && document.getElementById(id);
    if (!target) return;
    e.preventDefault();
    // Focusing the town box opens its list, which would cover the address box, so a button lands on the step's heading.
    const title = !a.matches('.skip') && target.closest('.step') && target.closest('.step').querySelector('h2');
    if (title) title.setAttribute('tabindex', '-1');
    const focusable = title || target.querySelector('input, button, textarea, summary') || target;
    const focus = () => focusable.focus({preventScroll: true});
    if (a.matches('.skip')) { target.scrollIntoView({block: 'start'}); focus(); }
    else window.ddGlide((target.closest('.step') || target).querySelector('.step-h') || target, 'start', focus);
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
        window.ddGlide(target, 'center');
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

  // A printed plan shows its folded details and sources too, then folds them back.
  window.addEventListener('beforeprint', () => document.querySelectorAll('#plan details:not([open])').forEach((d) => {
    d.dataset.ddPrintOpen = '1'; d.open = true; }));
  window.addEventListener('afterprint', () => document.querySelectorAll('#plan details[data-dd-print-open]').forEach((d) => {
    d.open = false; delete d.dataset.ddPrintOpen; }));
}
""".replace("__TOWN_NAMES__", json.dumps(town_names())).replace("__STATES__", json.dumps(address_states())).replace(
    "__ZIP_STARTS__", json.dumps(sorted({z[:2] for z in pl.ZIPS})))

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


def planned_as_area(geoid):
    """Planned from a county or state layer alone (a Census area, or a township with no waste program of its own)."""
    rules = RULESETS.get(geoid)
    return bool(rules and rules["town"].get("area")) or pl.is_area(geoid)


def unit(towns):
    """'areas' where a state is planned by Census area (no town government), else 'towns'."""
    return "areas" if all(planned_as_area(g) for g in towns) else "towns"


def coverage_count():
    """'573 towns and 27 areas', or '534 towns'."""
    areas = sum(1 for g in FULL if planned_as_area(g))
    towns = len(FULL) - areas
    return f"{towns:,} towns" + (f" and {areas:,} areas" if areas else "")


def coverage_tiles():
    """(name, detail) per verified area: each county with several verified towns, then single towns by name."""
    tiles = []
    for area, towns in GROUPED.items():
        tiles.append((area, f"{'all ' if len(towns) == AREA_SIZE[area] else ''}{len(towns)} {unit(towns)}"))
    tiles += [(RULESETS[g]["town"]["name"], RULESETS[g]["town"]["county"]) for g in FULL if area_of(g) not in GROUPED]
    return tiles


def hook_sign(_towns=None):
    """The signature: a full-width black band with the hook, then one tile per verified area (all of them, not two)."""
    if len(RULESETS) < 2:
        return ""
    tiles = "".join(f'<p><span>{esc(name)}</span><small>{esc(detail)}</small><i class="sq" aria-hidden="true" style="--n:{len(GROUPED.get(name, [name]))}"></i></p>'
                    for name, detail in coverage_tiles())
    return (f'<div class="hook band"><div class="hook-top"><div><p class="eyebrow">Same pile of stuff.</p>'
            f'<p class="hook-line">{"%d NJ towns" % len(RULESETS) if COVERED_STATES == ["NJ"] else coverage_count()}. Different plans.</p></div>'
            f'<div class="hook-count" aria-hidden="true"><p class="hook-num">{len(FULL):,}</p><p>{"towns" if COVERED_STATES == ["NJ"] else "places"} covered</p></div></div>'
            f'<div class="hook-towns hook-areas" aria-label="Towns OneTrip covers">{tiles}</div>'
            '<p class="sq-key" aria-hidden="true"><i class="sq" style="--n:1"></i>One square is one town{" or area" if any(planned_as_area(g) for g in FULL) else ""}.</p>'
            + (_towns or "") + '</div>')


def hook_markup(legend, towns, extra="", eyebrow=""):
    """The hook: an optional eyebrow, a legend, then one tile per town (the names are decoration; the legend says it)."""
    top = f'<p class="eyebrow">{eyebrow}</p>' if eyebrow else ""
    pair = (f'<div class="hook-towns" aria-hidden="true"><p>{icon("up-left")}{esc(towns[0])}</p>'
            f'<p>{esc(towns[1])}{icon("up-right")}</p></div>') if len(towns) == 2 else ""
    return f'<div class="hook{extra}">{top}<p class="hook-line">{legend}</p>{pair}</div>'


def verified_towns_text(strong=False):
    """'35 Burlington County towns, all 33 Ocean County towns and Old Bridge Township' (single towns by name)."""
    wrap = (lambda t: f"<strong>{esc(t)}</strong>") if strong else (lambda t: t)
    parts = []
    for area, towns in GROUPED.items():
        parts.append(wrap(f"{'all ' if len(towns) == AREA_SIZE[area] else ''}{len(towns)} {area} {unit(towns)}"))
    parts += [wrap(RULESETS[g]["town"]["name"]) for g in FULL if area_of(g) not in GROUPED]
    return ", ".join(parts[:-1]) + " and " + parts[-1] if len(parts) > 1 else "".join(parts)


def hero_stage():
    """The hero picture: the example pile in a row, a route line and a pin. Decoration only, so screen readers skip
    it and it has no words. This is the finished picture; static/motion.js plays the pile that leads up to it."""
    return (
        '<div class="mast-stage" aria-hidden="true">'
        '<svg class="st-route st-route-w" viewBox="0 0 812 400"><path d="M6 356H600C664 356 716 330 716 240"/></svg>'
        '<svg class="st-route st-route-n" viewBox="0 0 100 200" preserveAspectRatio="none"><path d="M0 176H90"/></svg>'
        '<span class="st-item st-laptop"><svg viewBox="0 0 76 76">'
        '<rect class="a" x="14" y="20" width="48" height="36" rx="4"/><rect class="b" x="20" y="26" width="36" height="24" rx="2"/>'
        '<path class="a" d="M14 56h48l8 12a4 4 0 0 1-3 6H9a4 4 0 0 1-3-6z"/></svg></span>'
        '<span class="st-item st-bag"><svg viewBox="0 0 76 76">'
        '<path class="a" d="M16 30h44l6 38a6 6 0 0 1-6 6H16a6 6 0 0 1-6-6z"/><path class="n" d="M26 38V20a12 12 0 0 1 24 0v18"/></svg></span>'
        '<span class="st-item st-paint"><svg viewBox="0 0 76 76">'
        '<path class="n" d="M16 30a22 22 0 0 1 44 0"/><rect class="a" x="12" y="28" width="52" height="46" rx="4"/>'
        '<path class="c" d="M12 32a4 4 0 0 1 4-4h44a4 4 0 0 1 4 4v10c-5 0-5 10-11 10s-5-10-11-10-5 16-11 16-5-16-10-16-4 6-9 6z"/></svg></span>'
        '<span class="st-item st-towels"><svg viewBox="0 0 76 76">'
        '<rect class="a" x="8" y="56" width="60" height="18" rx="9"/><rect class="d" x="11" y="38" width="54" height="18" rx="9"/>'
        '<rect class="b" x="8" y="20" width="60" height="18" rx="9"/></svg></span>'
        '<span class="st-ring"></span>'
        '<span class="st-pin"><svg viewBox="0 0 80 110">'
        '<path class="p" d="M40 108S6 70 6 40a34 34 0 0 1 68 0c0 30-34 68-34 68z"/><path class="st-check" d="m25 41 11 11 20-22"/></svg></span>'
        '</div>')


def masthead():
    towns = HOOK_TOWNS
    verified = verified_towns_text(strong=True)
    counties = [c.replace(" County", "") for c in planned_counties()]
    named = ", ".join(counties[:-1]) + (" and " if len(counties) > 1 else "") + counties[-1] if counties else ""
    county_line = (f"In the other towns across {esc(named)} {'counties' if len(counties) > 1 else 'County'}, it plans "
                   "hazardous waste drop-offs only, from the county's own pages. OneTrip doesn't "
                   "cover those towns' own policies yet. " if counties else "")
    how = ('<ol class="how" aria-label="How it works">'
           f'<li><span>1</span>Type your stuff, or snap a photo{picture("photo.jpg", 1280, 960)}</li>'
           f'<li><span>2</span>Confirm what each item is{picture("pile.jpg", 1280, 960)}</li>'
           f'<li><span>3</span>Get one trip, with every stop planned{picture("car.jpg", 1280, 960)}</li></ol>')
    bar = ('<nav class="mast-bar" aria-label="OneTrip"><div class="mast-pill">'
           f'<p class="mast-brand">{MARK}OneTrip</p><span class="mast-links"><a href="#town">Plan a trip</a>'
           '<a href="#about">Sources</a></span></div></nav>')
    others = [pl.STATE_NAMES[s] for s in LOOKUP_STATES       # states with towns OneTrip can't plan yet
              if s != "NJ" and any(row["state"] == s and g not in FULL_SET for g, row in pl.TOWNS.items())]
    cov = (f'<p class="mast-cov">OneTrip plans full trips in {verified}. {county_line}Anywhere else in New Jersey, it '
           "shows your county's hazardous waste program and the official directory."
           + (f" Elsewhere in {join_and(others) if len(others) < 40 else 'the other states'}, it shows the state's official programs and where to look." if others else "") + "</p>")
    return (f'<a class="skip" href="#town">Skip to Step 1: your town</a>'
            f'<header class="mast">{bar}<div class="mast-hero">'
            f'<p class="mast-eyebrow" data-enter>{"New Jersey household drop-off planner" if COVERED_STATES == ["NJ"] else ("Household drop-off planner for all 50 states" if len(ALL_STATES) >= 50 else "Household drop-off planner for " + states_phrase(ALL_STATES))}</p>'
            '<h1 data-enter>Turn a pile of stuff into one trip.</h1>'
            '<p class="mast-lede" data-enter>Type what you want to get rid of, or snap a photo of it. OneTrip '
            "suggests what each thing is, you confirm it, and your town's official policies decide where it goes.</p>"
            f'<p class="mast-fact" data-enter><span class="chip chip-ok">{icon("check")}{"%d New Jersey towns" % len(RULESETS) if COVERED_STATES == ["NJ"] else f"{coverage_count()} in {len(COVERED_STATES)} states"}</span> '
            + (f"Every stop follows official local policies. Everywhere else in {'all 50 states' if len(ALL_STATES) >= 50 else states_phrase(ALL_STATES)}, OneTrip points you to your state's official programs.</p>"
               if LIGHT else "Every stop follows official local policies</p>")
            + '<p class="mast-go" data-enter><a class="btn-primary" href="#town">Plan my trip</a></p>'
            + hero_stage() + '</div>'
            + how + before_after() + hook_sign(cov) + "</header>")


FOOTER = (f'<div class="town-pic">{picture("town.jpg", 1536, 864)}</div>'
          '<p class="foot band"><strong>Check before you go.</strong>A town or ZIP code is all OneTrip needs. If you add a '
          "street address, it stays in your browser until you open directions in Google Maps. Policies and hours can change, so check the official sources "
          "before you go.<small>The pictures on this page are illustrations made with AI, not real places. Built for "
          "Arbiter Hacks V1 with Python, scikit-learn and Gradio.</small></p>")


# Plain HTML on purpose: a Gradio textbox would send what is typed to the app. The page script reads this one.
ADDRESS_BOX = ('<div class="addr"><label for="dd-address">Street address <span>(optional)</span></label>'
               '<p id="dd-address-info">Finds your town and starts your directions. It stays in your browser.</p>'
               '<input id="dd-address" type="text" autocomplete="street-address" aria-describedby="dd-address-info" '
               f'placeholder="Street, town{", NJ" if COVERED_STATES == ["NJ"] else ""} and ZIP code"></div>')


def step_heading(n, title, sub=""):
    return (f'<div class="step-h"><p class="eyebrow" aria-hidden="true"><span class="step-n">{n}</span>Step {n} of 4</p><h2><span class="sr-only">Step {n} of 4: </span>{title}</h2></div>'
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
            "<p>A photo can show one item or a few. OneTrip adds a row for each kind of item it sees, and "
            "<strong>you confirm each one</strong>. It hasn't been tested on phone photos yet, so check every row, "
            "remove any that aren't there and add anything it missed. The photo is read on this computer and deleted "
            "right away.</p></div>")


def town_choices():
    """Every town in the lookup, the ones OneTrip can plan first."""
    verified = sorted(((pl.label(g), g) for g in RULESETS), key=lambda c: c[0])
    others = sorted(((pl.label(g), g) for g in pl.TOWNS if g not in RULESETS), key=lambda c: c[0])
    return verified + others


def plain(**kwargs):
    """An HTML block without Gradio's own frame or padding."""
    return gr.HTML(container=False, padding=False, js_on_load=None, **kwargs)


def busy_off(elem_id, go=""):
    """Client-side only: stop the button's spinner and, if asked, bring the next step into view."""
    then = f" window.ddGo && window.ddGo('{go}');" if go else ""
    return f"() => {{ window.ddBusy && window.ddBusy('{elem_id}', false);{then} }}"


gr.set_static_paths(paths=[ASSETS, STATIC])  # the before/after pictures and the page scripts

with gr.Blocks(title="OneTrip", analytics_enabled=False) as demo:
    rows_state = gr.State([])
    town_state = gr.State(CHESTERFIELD)
    quiet = {"show_progress": "hidden"}  # the buttons show their own working state (see JS)

    plain(value=masthead(), elem_id="masthead")

    with gr.Column(elem_classes="step"):
        plain(value=step_heading(1, "Where are you?"))
        town_dd = gr.Dropdown(town_choices(), value=CHESTERFIELD, label="Town or ZIP code" if len(LOOKUP_STATES) >= 50 else f"Town or ZIP code ({WHERE})",
                              allow_custom_value=True, filterable=True, elem_id="town",
                              info=("Any US town or ZIP code. Start typing a town, or type a 5-digit ZIP code and press Enter."
                                    if len(LOOKUP_STATES) >= 50 else "Start typing a town, or type a 5-digit ZIP code and press Enter."))
        with gr.Row(elem_id="address-row"):
            plain(value=ADDRESS_BOX)
            address_btn = gr.Button("Use this address", size="sm", min_width=150, elem_id="address-btn")
        address_place = gr.Textbox(visible=False)  # holds only a ZIP code or town name, never the address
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
            photo_in = gr.Image(label="A photo of one item or a few", sources=["upload", "webcam"], type="filepath",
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
                                 "OneTrip suggests what each one is. Fix anything that looks wrong."))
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
        plain(value=step_heading(4, "Get your trip plan"))
        day_dd = gr.Dropdown(day_choices(), value="", label="When do you want to go?", elem_id="day",
                             info="Not sure yet? Leave it as it is.")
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
    plain(value=FOOTER)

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
                      ).then(None, None, None, js="() => { window.ddBusy && window.ddBusy('compare-btn', false); window.ddCompare && window.ddCompare(); }")
    # Changing the town or the day re-plans an existing trip, so the same items can be compared:
    # same pile of stuff, two towns (or two days), two different plans.
    town_outputs = [town_state, town_html, town_pick]
    # always_last: a town or day entered while the previous one is still planning runs next, instead of
    # being dropped (Gradio's default), so the plan always matches the latest town in the box.
    latest = {"trigger_mode": "always_last", **quiet}
    changes = [town_dd.input(on_town, town_dd, town_outputs + [town_dd], **latest),
               town_pick.input(choose_town, town_pick, town_outputs, **latest
                               ).then(lambda geoid: gr.update(value=geoid), town_state, town_dd, **quiet),
               address_btn.click(on_address, [address_place, town_state], town_outputs + [town_dd],
                                 js="(_, town) => [window.ddPlace ? window.ddPlace() : null, town]", **latest),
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
        phone_cam = gr.Image(label="A photo of one item or a few", sources=["upload"], type="filepath", height=260,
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
