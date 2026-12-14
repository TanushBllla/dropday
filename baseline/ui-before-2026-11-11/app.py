"""DropDay web app (Gradio Blocks).

Flow: add items -> the model suggests what each one is -> the user confirms or
corrects it (and answers follow-up questions like paint type) -> the verified
rules for the person's town (data/rules*.json) build a trip plan grouped by facility.
Towns DropDay hasn't verified get the official directory instead (data/nj/statewide.json).

Run with:  python app.py
"""

import html
import tempfile
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import quote_plus

import gradio as gr

import model as ml
import photo as ph
import places as pl
import rules as rl

CONFIG = ml.load_config()  # settings and pre-fill rule chosen by train.py
MODEL = ml.train(settings=CONFIG["settings"])
POLICY = CONFIG["policy"]
PHOTO_MODEL = ph.load_enabled_model()  # None (manual selection) until a model passes the phone-photo test
CHESTERFIELD, OLD_BRIDGE = "3400512670", "3402354705"  # Census town ids
RULESETS = {geoid: rl.load(rl.DATA / name) for geoid, name in pl.STATEWIDE["verified_towns"].items()}
RULES = RULESETS[CHESTERFIELD]  # item labels and questions are the same in every town's rules (tested)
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
    hour, minute = map(int, hhmm.split(":"))
    suffix = "AM" if hour < 12 else "PM"
    return f"{hour % 12 or 12}:{minute:02d} {suffix}"


def format_hours(regular_hours):
    """{'Tue': [['07:30','19:30']], ...} -> 'Tue, Thu 7:30 AM–7:30 PM; Sat, Sun 8:00 AM–3:00 PM'"""
    by_time = {}
    for day in rl.DAYS:
        for start, end in regular_hours.get(day, []):
            by_time.setdefault((start, end), []).append(day)
    return "; ".join(
        f"{', '.join(days)} {format_time(start)}–{format_time(end)}"
        for (start, end), days in by_time.items()
    )


def link(url, text):
    return f'<a href="{html.escape(url)}" target="_blank" rel="noopener">{esc(text)}</a>'


def directions_link(address):
    return "https://www.google.com/maps/dir/?api=1&destination=" + quote_plus(address)


def source_links(source_ids, sources=None):
    sources = sources or RULES["sources"]
    parts = []
    for sid in dict.fromkeys(source_ids):  # keep order, drop repeats
        src = sources[sid]
        parts.append(f"{link(src['url'], src['title'])} (checked {src['last_checked']})")
    return '<p class="sources">Sources: ' + "; ".join(parts) + "</p>"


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
                        "For an empty can or anything else, pick <strong>Something else</strong>: DropDay has no "
                        "verified local rule for empty spray cans, so it will tell you who to ask.")
    if s["reason"] == "unsupported_close":
        item = next(c for c in s["choices"] if c != "not_supported")
        return row_card(heading, "clarify", f"DropDay can't tell if this is <strong>{esc(label(item))}</strong> or something "
                        "it doesn't cover yet. Tap the one that fits: if it's neither, pick <strong>Something else</strong>.")
    if s["reason"] in ("lookalike_pair", "small_margin"):
        first, second = (f"<strong>{esc(label(c))}</strong>" for c in s["choices"][:2])
        return row_card(heading, "clarify", f"DropDay can't tell if this is {first} or {second}. Tap the one that fits.")
    if not s["preselect"]:
        return row_card(heading, "clarify", "DropDay won't guess this one. Tap the closest match, or choose from the full list.")
    if s["label"] == "not_supported":
        return row_card(heading, "unsupported", f"This looks like something DropDay doesn't cover yet ({score}). Pick an item below if it's one of these.")
    if rl.question(RULES, s["label"]):
        return row_card(heading, "detail", f"DropDay suggests {best} ({score}). Answer the question below so it knows where this goes.")
    return row_card(heading, "matched", f"DropDay suggests {best} ({score}). Change it below if that's wrong.")


def chosen_hint(texts, i, item_id, detail):
    """The row's note after the user picks an item or answers its question."""
    heading = esc(f"“{texts[i]}”") if i < len(texts) and texts[i] else f"Item {i + 1}"
    if not item_id:
        return row_card(heading, "clarify", "Choose what it is below.")
    if item_id == "not_supported":
        return row_card(heading, "unsupported", "DropDay won't add this to your trip. It will tell you who to ask instead.")
    if rl.question(RULES, item_id) and not detail:
        return row_card(heading, "detail", f"You chose <strong>{esc(label(item_id))}</strong>. Answer the question below so DropDay knows where this goes.")
    chosen = label(item_id) + (f" ({detail.lower()})" if detail else "")
    return row_card(heading, "ready", f"You chose <strong>{esc(chosen)}</strong>.")


def quick_update(choices):
    """One-tap buttons with the likely answers. Shown only when DropDay asks instead of guessing."""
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
    if not lines:
        return show_rows([], [], [], [], "Type at least one item, one per line, or use **Add an item by hand**.")
    status = ("Check each item and answer any questions. Pressing **Make my trip plan** "
              "confirms the items as they're shown.")
    if len(lines) > MAX_ITEMS:
        status = f"DropDay plans up to {MAX_ITEMS} items at a time, so only the first {MAX_ITEMS} are below. " + status
        lines = lines[:MAX_ITEMS]
    suggestions = [ml.suggest(MODEL, line, POLICY) for line in lines]
    hints = [row_hint(line, s) for line, s in zip(lines, suggestions)]
    values = [s["label"] if s["preselect"] else None for s in suggestions]
    return show_rows(lines, hints, values, [s["choices"] for s in suggestions], status)


def append_row(texts, text, hint, value, choices, status):
    """Add one row after the existing ones, leaving their answers untouched."""
    texts = list(texts)
    if len(texts) >= MAX_ITEMS:
        return ([texts, f"DropDay plans up to {MAX_ITEMS} items at a time.", gr.update()]
                + [gr.update()] * (5 * MAX_ITEMS) + [gr.update()] * 4)
    i = len(texts)
    texts.append(text)
    updates = [[gr.update()] * MAX_ITEMS for _ in range(5)]
    updates[0][i] = gr.update(visible=True)
    updates[1][i] = gr.update(value=hint(texts, i))
    updates[2][i] = gr.update(value=value)
    updates[3][i] = detail_update(value)
    updates[4][i] = quick_update(choices)
    return ([texts, status, gr.update()] + [u for group in updates for u in group]
            + [gr.update(visible=True), gr.update(visible=True), gr.update(visible=False), gr.update(visible=True)])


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
            return row_card(heading, "clarify", "Photo suggestions aren't turned on yet, so DropDay won't guess from "
                            "the photo. Choose what it is below. " + retry)
        if s["status"] == "spray_can":
            return row_card(heading, "clarify", "This looks like a spray can. A photo can't show what's in it or "
                            "whether it's empty, so tap <strong>Aerosol or spray can</strong> below and DropDay "
                            "will ask.")
        score = f"photo score {s['ranked'][0][1]:.2f}"  # a ranking score, not a chance of being right
        if s["status"] == "sure":
            best = f"<strong>{esc(label(s['preselect']))}</strong>"
            if rl.question(RULES, s["preselect"]):
                return row_card(heading, "detail", f"The photo looks like {best} ({score}). A photo can't show "
                                "the type, so answer the question below. Change it if that's wrong.")
            return row_card(heading, "matched", f"The photo looks like {best} ({score}). Change it below if that's wrong.")
        options = " or ".join(f"<strong>{esc(label(c))}</strong>" for c in s["choices"]) or "something else"
        return row_card(heading, "clarify", f"DropDay isn't sure from the photo. It might be {options}. Tap the one "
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
        return [gr.update()] * (3 + 5 * MAX_ITEMS + 4) + [gr.update()]
    try:
        img = ph.load_image(path)
    except Exception:
        img = None
    finally:
        forget_upload(path)
    if img is None:
        return ([list(texts), "DropDay couldn't open that photo. Try a JPG or PNG, or type the item instead.",
                 gr.update()] + [gr.update()] * (5 * MAX_ITEMS + 4) + [gr.update(value=None)])
    s = ph.suggest(PHOTO_MODEL, img)
    del img
    name = f"Photo {sum(1 for t in texts if t.startswith('Photo ')) + 1}"
    status = ("Check the photo's suggestion below and answer any questions. The photo has already been deleted. "
              "Pressing **Make my trip plan** confirms the items as they're shown.")
    return append_row(texts, name, photo_hint(s), s["preselect"], s["choices"], status) + [gr.update(value=None)]


# ---------- where: town or ZIP (New Jersey only, never a street address) ----------

def town_status(geoid):
    if not geoid:
        return ""
    if pl.is_verified(geoid):
        return f"✓ **{pl.label(geoid)}.** DropDay has verified trip planning here."
    return (f"**{pl.label(geoid)}.** DropDay hasn't verified this town yet, so it will point you to the "
            "official directory instead of planning stops.")


def resolve_town(query):
    """Town-or-ZIP box -> (town id or None, status text, town picker update)."""
    result = pl.search(query)
    hide = gr.update(visible=False, choices=[], value=None)
    if result["status"] == "found":
        geoid = result["candidates"][0]
        return geoid, town_status(geoid), hide
    if result["status"] == "ambiguous":
        what = "ZIP code covers" if query.strip().isdigit() else "name matches"
        return (None, f"That {what} more than one town. Choose yours below.",
                gr.update(visible=True, value=None, choices=[(pl.label(g), g) for g in result["candidates"]]))
    if result["status"] == "empty":
        return None, "Type a New Jersey town or ZIP code.", hide
    return (None, f"No New Jersey town or ZIP code matches “{esc(query.strip())}”. Check the spelling, "
                  "or try your ZIP code.", hide)


def choose_town(geoid):
    return geoid, town_status(geoid), gr.update(visible=False)


# ---------- step 3: view your trip ----------

def day_choices(today_override=None):
    """'Any day' plus the next six weeks. Past dates are never offered."""
    start = today_override or today()
    days = [start + timedelta(days=i) for i in range(42)]
    return [("Any day (show regular hours)", "")] + [(day_label(d), d.isoformat()) for d in days]


def day_label(day):
    return f"{day:%a}, {day:%b} {day.day}"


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
    for i, text in enumerate(texts):
        name = esc(f"“{text}”") if text else f"Item {i + 1}"
        if not items[i]:
            missing.append(f"<li><strong>{name}</strong>: choose what it is.</li>")
        elif rl.question(RULES, items[i]) and not details[i]:
            missing.append(f"<li><strong>{name}</strong>: {esc(rl.question(RULES, items[i]))}</li>")
        else:
            confirmed.append({"text": text, "item": items[i], "detail": details[i]})
    return confirmed, missing


def needs_more(title, body, items=()):
    return (f'<section class="needs-more" role="alert"><h2>{title}</h2><p>{body}</p>'
            + (f"<ul>{''.join(items)}</ul>" if items else "") + "</section>")


def make_plan(texts, town, day_iso, *values):
    if not texts:
        return '<p class="placeholder">Add at least one item first.</p>'
    if not town:
        return needs_more("Choose your town", "Pick your town above so DropDay knows which local rules apply.")
    try:
        day = parse_day(day_iso)
    except ValueError:
        return needs_more("Pick another day", "That day has passed. Choose a visit day from today on.")
    confirmed, missing = confirm_items(texts, values)
    if missing:
        return needs_more("Almost there", "DropDay needs one more answer for these items. Your other answers are kept.", missing)
    if town not in RULESETS:
        return format_directory(town, confirmed)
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
        out += f'<p class="visit-warn" role="note">{esc(status["reason"].capitalize())}. Call or check before you go.</p>'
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
    return line


def stop_block(n, stop, day, first, rules):
    f = stop["facility"]
    before = list(f["eligibility"]) + list(f["prep"]) + [p for e in stop["items"] for p in e.get("prep", [])]
    before_cls = "before" if f.get("eligibility_known", True) else "before unknown"
    phone = f'<br>Phone {esc(f["phone"])}' if f["phone"] else ""
    item_sources = [sid for e in stop["items"] for sid in e["sources"]]
    return (f'<section class="stop"><p class="stop-num">Stop {n}</p><h3>{esc(f["name"])}</h3>'
            + visit_block(stop, day, first)
            + f'<h4>Bring</h4>{bullet_list((bring_line(e, day) for e in stop["items"]), "bring")}'
            + (f'<h4>Before you go</h4>{bullet_list((esc(b) for b in before), before_cls)}' if before else "")
            + f'<h4>Where</h4><p class="addr">{esc(f["address"])}<br><span class="muted">{esc(f["where"])}</span>{phone}</p>'
            + f'<p class="directions">{link(directions_link(f["address"]), "Directions in Google Maps")}</p>'
            + source_links(f["sources"] + item_sources, rules["sources"]) + "</section>")


def summary_block(plan, rules):
    stops, day = plan["stops"], plan["day"]
    plural = "" if len(stops) == 1 else "s"
    title = f"Your trip for {day_label(day)}: {len(stops)} stop{plural}" if day else f"Your trip: {len(stops)} stop{plural}"
    routed = sum(len(s["items"]) for s in stops) + len(plan["home"])
    total = routed + len(plan["check_first"]) + sum(len(s["items"]) for s in plan["not_this_day"])
    out = [f'<p class="trip-where">{esc(rules["town"]["name"])}, {esc(rules["town"]["county"])}</p><h2>{title}</h2>',
           f'<p class="coverage"><strong>{routed} of {count(range(total))} placed</strong> using verified local rules.</p>']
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
        out.append('<p class="visit-warn" role="note">Holiday: at least one stop hasn\'t published holiday hours. '
                   "Call or check before you go.</p>")
    checked, days_old = rules_checked(rules)
    meta = f"Rules last checked {checked:%b} {checked.day}, {checked.year}."
    out.append(f'<p class="meta">{meta}</p>')
    if days_old > STALE_AFTER_DAYS:
        out.append(f'<p class="visit-warn" role="note">These rules were checked {days_old} days ago and '
                   "may be out of date. Check the sources before you go.</p>")
    return '<header class="trip-head">' + "".join(out) + "</header>"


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
            nxt = (f"Next confirmed date: {day_label(next_day)}, {times(status['hours'])}."
                   if next_day else "No confirmed date found in the next two months.")
            entries.append(f"{names}: {esc(stop['facility']['name'])} ({esc(stop['status']['reason'])}). {nxt}")
        out.append(f'<section class="not-today"><h3>Not possible on {day_label(day)}</h3>'
                   + bullet_list(entries) + "</section>")
    if plan["check_first"]:
        entries = []
        for e in plan["check_first"]:
            extra = f" {esc(rules['fallback_contact'])}" if e["type"] == "none" else ""
            kind = "" if e["item"] == "not_supported" else f' <span class="kind">({item_kind(e)})</span>'
            entries.append(f"<strong>{item_name(e)}</strong>{kind}. {esc(e['why'])}{extra}")
        out.append('<section class="check-first"><h3>Needs checking before you go</h3>'
                   "<p>DropDay didn't add these to your trip.</p>" + bullet_list(entries)
                   + source_links([sid for e in plan["check_first"] for sid in e["sources"]], rules["sources"]) + "</section>")
    if plan["home"]:
        out.append('<section class="home"><h3>No trip needed</h3>'
                   + bullet_list(f"<strong>{item_name(e)}</strong> <span class=\"kind\">({item_kind(e)})</span>. {esc(e['why'])}"
                                 for e in plan["home"])
                   + source_links([sid for e in plan["home"] for sid in e["sources"]], rules["sources"]) + "</section>")
    return '<div class="trip">' + "".join(out) + "</div>"


def format_directory(geoid, confirmed):
    """Directory-only result for a town DropDay hasn't verified: official links, no stops or hours."""
    county, info = pl.county_info(geoid)
    links = [f"{link(info['recycle_coach_url'], f'Recycle Coach for {county}')} (NJDEP): your town's recycling "
             "rules and drop-off information.",
             f"County recycling coordinator: {esc(info['coordinator_agency'])} (NJDEP list)."]
    if "official_page" in info:
        page = info["official_page"]
        links.append(f"{link(page['url'], page['title'])} (checked {page['last_checked']}).")
    note = f'<p class="visit-warn" role="note">{esc(info["note"])}</p>' if info.get("note") else ""
    items = (f"<strong>{item_name({**c, 'label': label(c['item'])})}</strong> "
             f"<span class=\"kind\">({item_kind({**c, 'label': label(c['item'])})})</span>" for c in confirmed)
    return ('<div class="trip"><header class="trip-head">'
            f'<p class="trip-where">{esc(pl.label(geoid))}</p><h2>Directory only</h2>'
            '<p class="visit-warn" role="note">DropDay hasn\'t verified trip planning for this town, so it won\'t '
            "suggest stops, hours or a visit day. Use the official directory below.</p>" + note + "</header>"
            '<section class="directory"><h3>Where to check</h3>' + bullet_list(links) + "</section>"
            '<section class="home"><h3>Your confirmed items</h3>' + bullet_list(items) + "</section>"
            + source_links(["njdep_recycle_coach", "njdep_coordinators"], pl.STATEWIDE["sources"]) + "</div>")


def plan_text(plan, rules=None):
    """A plain-text checklist of the trip, to save or print."""
    rules = rules or RULES
    checked, _ = rules_checked(rules)
    day = plan["day"]
    out = [f"DropDay trip checklist: {rules['town']['name']}{' for ' + day_label(day) if day else ''} "
           f"(made {today().isoformat()})",
           f"Rules last checked {checked.isoformat()}. Hours can change: check the sources before you go.", ""]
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
        out += [f"Where: {f['address']} ({f['where']})"] + ([f"Phone: {f['phone']}"] if f["phone"] else [])
        out += [f"Note: {note}" for note in f["schedule_notes"]] + [""]
    if plan["not_this_day"]:
        out += [f"NOT POSSIBLE ON {day_label(day).upper()}"]
        for stop in plan["not_this_day"]:
            next_day, status = stop["next_open"]
            nxt = f"next confirmed date {day_label(next_day)}, {times(status['hours'])}" if next_day else "no date in 2 months"
            out += [f"- {', '.join(e['text'] or e['label'] for e in stop['items'])}: {stop['facility']['name']} "
                    f"({stop['status']['reason']}); {nxt}"]
        out += [""]
    if plan["check_first"]:
        out += ["NEEDS CHECKING (not in this trip)"]
        out += [f"- {e['text'] or e['label']}: {e['why']}" for e in plan["check_first"]] + [""]
    if plan["home"]:
        out += ["NO TRIP NEEDED"] + [f"- {e['text'] or e['label']}: {e['why']}" for e in plan["home"]] + [""]
    out += ["Sources:"] + [f"- {s['title']}: {s['url']}" for s in rules["sources"].values()]
    return "\n".join(out) + "\n"


def checklist_file(texts, town, day_iso, *values):
    """Offer the trip as a downloadable text file once every item is confirmed (verified towns only)."""
    confirmed, missing = confirm_items(texts, values) if texts else ([], ["empty"])
    try:
        day = parse_day(day_iso)
    except ValueError:
        missing = ["past day"]
    if missing or town not in RULESETS:
        return gr.update(visible=False, value=None)
    rules = RULESETS[town]
    path = Path(tempfile.mkdtemp(prefix="dropday-")) / "dropday-trip.txt"
    path.write_text(plan_text(rl.build_plan(rules, confirmed, day, today()), rules), encoding="utf-8")
    return gr.update(visible=True, value=str(path))


def refresh_plan(plan_now, texts, town, day_iso, *values):
    """Re-plan after a town or day change, but only if a plan (or its prompt) is already showing."""
    if texts and plan_now and ('class="trip"' in plan_now or "needs-more" in plan_now):
        return make_plan(texts, town, day_iso, *values)
    return gr.update()


def refresh_checklist(plan_now, texts, town, day_iso, *values):
    if texts and plan_now and 'class="trip"' in plan_now:
        return checklist_file(texts, town, day_iso, *values)
    return gr.update(visible=False, value=None)


def about_markdown():
    n_train = len(ml.load_examples(ml.TRAIN_CSV)[0])
    towns = []
    for rules in RULESETS.values():
        sources = "\n".join(f"- [{s['title']}]({s['url']}), last checked {s['last_checked']}"
                            for s in rules["sources"].values())
        flags = "\n".join(f"- **{f['topic']}:** {f['detail']}" for f in rules["verification_flags"])
        towns.append(f"**{rules['town']['name']}, {rules['town']['county']}: official sources**\n{sources}\n\n"
                     f"**Flagged for verification**\n{flags}")
    town_text = "\n\n".join(towns)
    return f"""
**How it works.** A small machine-learning model (TF-IDF features + logistic regression, trained on
{n_train} synthetic starter phrases written for this project) suggests what each line is. You confirm or
correct every suggestion. Only then does DropDay look up the official rule for that item in your town. The
model never decides where anything goes.

**When DropDay asks instead of guessing.** It leaves the answer blank and shows one-tap choices when
the model's top score is below {POLICY['min_score']}, when its top two guesses are close, when those two are
look-alike items (like paper vs. plastic bags, or paint vs. paint remover), and always for words that could
mean two things ("bags", "sacks", "notebook", "oil"). These cutoffs were chosen on validation data, not
test data. Paint and batteries always get a follow-up question, because the type changes where they go.
The model score ranks the model's guesses. It is not the chance that the guess is right.

**Where DropDay plans trips.** Verified towns: {", ".join(r["town"]["name"] for r in RULESETS.values())}.
For every other New Jersey town it shows the official directory instead: NJDEP's Recycle Coach page and
county recycling coordinator ([NJDEP list]({pl.STATEWIDE["sources"]["njdep_coordinators"]["url"]})).
Town and ZIP lookup uses Census 2020 data; Census ZIP areas approximate USPS ZIP codes.

{town_text}

**Privacy.** DropDay never asks for your home address, only a town or ZIP code. It only shows public facility addresses.
"""


# ---------- look: a calm local field guide (warm neutrals, one deep green) ----------

THEME = gr.themes.Base(
    primary_hue="green",
    neutral_hue="stone",
    font=[gr.themes.GoogleFont("Public Sans"), "system-ui", "sans-serif"],
).set(
    body_background_fill="#F3F0E8",
    body_background_fill_dark="#161915",
    background_fill_primary="#F3F0E8",
    background_fill_primary_dark="#161915",
    background_fill_secondary="#FFFDF8",
    background_fill_secondary_dark="#1F231E",
    block_background_fill="#FFFDF8",
    block_background_fill_dark="#1F231E",
    block_border_color="#D9D2C3",
    block_border_color_dark="#3A4037",
    border_color_primary="#D9D2C3",
    border_color_primary_dark="#3A4037",
    body_text_color="#20241E",
    body_text_color_dark="#ECEBE4",
    body_text_color_subdued="#565B51",
    body_text_color_subdued_dark="#B3B6AB",
    block_label_text_color="#20241E",
    block_label_text_color_dark="#ECEBE4",
    block_title_text_color="#20241E",
    block_title_text_color_dark="#ECEBE4",
    input_background_fill="#FFFFFF",
    input_background_fill_dark="#121411",
    input_border_width="1px",
    input_border_color="#918775",       # 3.54:1 against the input fill (was #B9B09E, 2.15:1)
    input_border_color_dark="#747C70",  # 4.29:1 (was #4A5046 at 0px, so no visible edge)
    input_border_color_hover="#918775",
    input_border_color_hover_dark="#747C70",
    input_border_color_focus="#1D5B3A",
    input_border_color_focus_dark="#8FCFA8",
    color_accent="#1D5B3A",
    color_accent_soft="#E4EEE6",
    color_accent_soft_dark="#233A2B",
    checkbox_background_color_selected="#1D5B3A",
    checkbox_background_color_selected_dark="#2E7A51",
    checkbox_border_color_selected="#1D5B3A",
    checkbox_border_color_selected_dark="#2E7A51",
    button_primary_background_fill="#1D5B3A",
    button_primary_background_fill_dark="#2E7A51",
    button_primary_background_fill_hover="#164A2F",
    button_primary_background_fill_hover_dark="#276A46",
    button_primary_border_color="#1D5B3A",
    button_primary_border_color_dark="#2E7A51",
    button_primary_text_color="#FFFFFF",
    button_primary_text_color_dark="#FFFFFF",
    button_secondary_background_fill="#FFFDF8",
    button_secondary_background_fill_dark="#1F231E",
    button_secondary_background_fill_hover="#ECE8DE",
    button_secondary_background_fill_hover_dark="#2A2F28",
    button_secondary_border_color="#B9B09E",
    button_secondary_border_color_dark="#4A5046",
    button_secondary_text_color="#20241E",
    button_secondary_text_color_dark="#ECEBE4",
    link_text_color="#1D5B3A",
    link_text_color_dark="#8FCFA8",
    link_text_color_hover="#164A2F",
    link_text_color_hover_dark="#B5E2C6",
    button_border_width="1px",
    block_radius="12px",
    block_shadow="none",
    block_shadow_dark="none",
)

CSS = """
:root { --dd-surface: #FFFDF8; --dd-border: #D9D2C3; --dd-green: #1D5B3A; --dd-green-text: #1D5B3A;
        --dd-green-soft: #E4EEE6; --dd-amber-bg: #FBEFD5; --dd-amber-text: #6B4700; --dd-amber-border: #C99A3E;
        --dd-off-bg: #ECE8E0; --dd-off-text: #4D5149; --dd-muted: #565B51; --dd-focus: #1D5B3A; }
.dark { --dd-surface: #1F231E; --dd-border: #3A4037; --dd-green: #2E7A51; --dd-green-text: #8FCFA8;
        --dd-green-soft: #233A2B; --dd-amber-bg: #3A2F17; --dd-amber-text: #F2D28B; --dd-amber-border: #9A7A33;
        --dd-off-bg: #2B2E29; --dd-off-text: #C9CBC2; --dd-muted: #B3B6AB; --dd-focus: #8FCFA8; }
.gradio-container { max-width: 720px !important; margin: 0 auto !important; }

/* Text roles: title, step heading, stop name, body, metadata */
#title h1 { font-size: 2rem; letter-spacing: -0.02em; margin: .25rem 0 .15rem; }
#title p { margin: 0; font-size: 1.05rem; color: var(--dd-muted); }
.step-heading h2 { font-size: 1.2rem; margin: 1.4rem 0 .1rem; }
.secondary-actions { gap: .5rem !important; }
#town input { font-weight: 600; }
#town-note p { margin: .1rem 0 0; color: var(--dd-muted); font-size: .95rem; }
#photo-note p { margin: 0; padding: .4rem .75rem .6rem; color: var(--dd-muted); font-size: .9rem; }
#photo-path, #photo-path > .styler, #photo-note { background: var(--dd-surface) !important; }
.trip-where { margin: 0; font-size: .9rem; font-weight: 600; color: var(--dd-green-text); }

/* Step 2: each item with its status beside it. A badge only when the person must act. */
.item-row { border: 1px solid var(--dd-border) !important; border-radius: 10px !important; background: var(--dd-surface) !important; }
.item-row .item-row { border: 0 !important; }  /* Gradio repeats the class on an inner div */
.block.item-hint { background: var(--dd-surface) !important; padding: 0 !important; }  /* hide Gradio's separator fill */
.prose.item-hint { padding: 0 !important; }
.item-hint .html-container { padding: .85rem 1rem .3rem !important; }
#plan .html-container { padding: 0 !important; }
.item-head { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: .3rem .75rem; }
.item-name { font-weight: 600; font-size: 1.05rem; margin: 0; }
.item-note { margin: .3rem 0 0; color: var(--dd-muted); }
.tag { display: inline-block; font-size: .82rem; font-weight: 600; padding: .12rem .55rem; border-radius: 999px;
       border: 1px solid transparent; white-space: nowrap; }
.status-ok { font-size: .88rem; font-weight: 600; color: var(--dd-green-text); white-space: nowrap; }
.tag-ask { background: var(--dd-amber-bg); color: var(--dd-amber-text); border-color: var(--dd-amber-border); }
.tag-off { background: var(--dd-off-bg); color: var(--dd-off-text); }

/* One-tap choices: the radio options look and act like large buttons */
.quick-pick { padding: .2rem 1rem .6rem !important; }
.quick-pick .wrap { gap: .5rem !important; }
.quick-pick label { border: 1.5px solid var(--dd-green) !important; border-radius: 999px !important;
                    background: var(--dd-surface) !important; min-height: 44px; padding: .45rem 1rem !important;
                    font-weight: 600; cursor: pointer; }
.quick-pick label:has(input:checked), .quick-pick label.selected { background: var(--dd-green) !important; color: #fff !important; }
.quick-pick label:has(input:checked) span, .quick-pick label.selected span { color: #fff !important; }
.quick-pick label:has(input:focus-visible) { outline: 3px solid var(--dd-focus); outline-offset: 2px; }
/* Choice confirmed: the fill and edge ease for 120 ms. Gradio's own 0.2 s "all" transition turned the
   text white before the fill arrived and delayed the focus outline. The text color switches in one step
   at the point where the fill keeps it readable (about 60 ms in when selecting, 20 ms when clearing),
   so it never fades through a low-contrast midpoint. Focus stays instant. */
.quick-pick label, .quick-pick label span {
  transition: background-color 120ms ease-out, border-color 120ms ease-out, color 20ms steps(1, end) !important; }
.quick-pick label:has(input:checked), .quick-pick label:has(input:checked) span {
  transition: background-color 120ms ease-out, border-color 120ms ease-out, color 60ms steps(1, end) !important; }
.quick-pick input { position: absolute; opacity: 0; }

/* Step 3: the trip checklist. One surface; stops separated by space and a rule, not boxes. */
.trip { background: var(--dd-surface); border: 1px solid var(--dd-border); border-radius: 10px; padding: 1.1rem 1.2rem .4rem; }
.trip-head h2 { font-size: 1.35rem; margin: 0 0 .35rem; }
.trip-head .when { font-size: 1.05rem; margin: 0 0 .35rem; }
.meta, .muted, .placeholder, .sources, .visit-label, .why, .kind, .schedule-notes { color: var(--dd-muted); }
.meta { font-size: .9rem; margin: .2rem 0 0; }
.trip-head .coverage { font-size: 1.05rem; margin: 0 0 .35rem; }
#plan p { display: block; }  /* Gradio's prose styles can make paragraphs inline */
#plan li { font-size: 1rem; }
#plan .schedule-notes li { font-size: .88rem; }
.stop { border-top: 2px solid var(--dd-border); margin-top: 1.4rem; padding-top: 1.1rem; }
.stop-num { margin: 0; font-size: .9rem; font-weight: 700; color: var(--dd-green-text); }
.stop h3 { font-size: 1.25rem; line-height: 1.3; margin: .1rem 0 .5rem; }
.stop h4 { font-size: .95rem; margin: .9rem 0 .2rem; }
.visit-time { font-size: 1.1rem; font-weight: 700; margin: 0; }
.visit-label { font-size: .9rem; margin: .1rem 0 0; }
.visit-warn { font-size: .95rem; margin: .35rem 0 0; padding: .4rem .6rem; border-left: 4px solid var(--dd-amber-border);
              background: var(--dd-amber-bg); color: var(--dd-amber-text); border-radius: 4px; }
.schedule-notes { font-size: .88rem; margin: .3rem 0 0; padding-left: 1.1rem; }
#plan ul.bring, #plan ul.before { margin: .1rem 0 0; padding-left: 1.15rem; }
#plan li + li { margin-top: .4rem; }
.bring .why { display: block; font-size: .9rem; }
.before.unknown li { color: var(--dd-amber-text); }
.addr { margin: 0; overflow-wrap: anywhere; }
.directions { margin: .3rem 0 0; font-weight: 600; }
.sources { font-size: .86rem; margin: .8rem 0 .6rem; overflow-wrap: anywhere; }
.not-today, .check-first, .home { border-top: 2px solid var(--dd-border); margin-top: 1.4rem; padding-top: 1rem; }
.not-today h3, .check-first h3, .home h3 { font-size: 1.1rem; margin: 0 0 .3rem; }
.not-today, .check-first { border-top-color: var(--dd-amber-border); }
.not-today ul, .check-first ul, .home ul { padding-left: 1.15rem; margin: .2rem 0 0; }
.needs-more { background: var(--dd-surface); border: 1px solid var(--dd-amber-border); border-left: 5px solid var(--dd-amber-border);
              border-radius: 10px; padding: .9rem 1.1rem; }
.needs-more h2 { font-size: 1.2rem; margin: 0 0 .3rem; }
#plan a { color: var(--link-text-color); text-underline-offset: 2px; }
a:focus-visible, button:focus-visible, input:focus-visible, textarea:focus-visible {
  outline: 3px solid var(--dd-focus) !important; outline-offset: 2px; transition: none !important; }
/* A different town's plan arrived: one 160 ms settle on the summary (town, stops, items placed,
   "need checking"). Its text is already final; only opacity and 4 px of movement change. */
@keyframes dd-arrive { from { opacity: .55; transform: translateY(4px); } to { opacity: 1; transform: none; } }
#plan .trip-head.dd-arrive { animation: dd-arrive 160ms ease-out; }
@media (prefers-reduced-motion: reduce) {
  .quick-pick label, .quick-pick label span,
  .quick-pick label:has(input:checked), .quick-pick label:has(input:checked) span { transition: none !important; }
  #plan .trip-head.dd-arrive { animation: none; }
}
@media (max-width: 560px) {
  #title h1 { font-size: 1.75rem; }
  .trip { padding: 1rem .95rem .3rem; }
}
"""

# Marks the trip summary when a plan for a *different* town arrives (or a town's Directory-only page).
# Gradio patches the plan's HTML in place, which drops our data-dd-seen flag, so each update is checked
# once. Same-town re-renders, day changes and the "Almost there" prompt don't trigger it. The class is
# removed and styles flushed before re-adding, so a rapid second switch restarts the effect (the latest
# plan wins). CSS above does the motion and turns it off for reduced motion.
JS = """
() => {
  let lastTown = null;
  new MutationObserver(() => {
    const head = document.querySelector('#plan .trip-head');
    if (!head || head.dataset.ddSeen) return;
    head.dataset.ddSeen = '1';
    const town = (head.querySelector('.trip-where')?.textContent || '').trim();
    head.classList.remove('dd-arrive');
    if (lastTown !== null && town !== lastTown) { void head.offsetWidth; head.classList.add('dd-arrive'); }
    lastTown = town;
  }).observe(document.body, {childList: true, subtree: true, attributes: true, attributeFilter: ['data-dd-seen']});
}
"""

with gr.Blocks(title="DropDay", analytics_enabled=False) as demo:
    rows_state = gr.State([])

    gr.Markdown("# DropDay\nTurn a pile of stuff into one verified drop-off trip in New Jersey.", elem_id="title")

    gr.Markdown("## Step 1 of 3: Add your items", elem_classes="step-heading")
    town_state = gr.State(CHESTERFIELD)
    town_box = gr.Textbox(value="Chesterfield", label="Town or ZIP code (New Jersey)", max_lines=1,
                          info="No street address needed. Press Enter or move on to look it up.", elem_id="town")
    town_note = gr.Markdown(town_status(CHESTERFIELD), elem_id="town-note")
    town_pick = gr.Radio([], label="Which town do you mean?", visible=False, elem_classes="quick-pick")
    items_box = gr.Textbox(label="What are you getting rid of?", info="One item per line, in your own words.",
                           lines=4, placeholder=EXAMPLE)
    day_dd = gr.Dropdown(day_choices(), value="", label="Visit day (optional)",
                         info="Pick a day to check published closures. Change it to compare plans.")
    suggest_btn = gr.Button("Suggest items", variant="primary")
    with gr.Row(elem_classes="secondary-actions"):
        example_btn = gr.Button("Try the example", size="sm", min_width=140)
        add_btn = gr.Button("Add an item by hand", size="sm", min_width=140)
    with gr.Group(elem_id="photo-path"):
        photo_in = gr.Image(label="Or: Take a photo / Upload a photo (optional, one item per photo)",
                            sources=["upload", "webcam"], type="filepath", height=220, elem_id="photo", buttons=[],
                            placeholder="Drop a photo here or click to upload. On a phone you can use the camera.")
        gr.Markdown("The photo only suggests a category for you to confirm. It's checked on this computer "
                    "and deleted right away.", elem_id="photo-note")

    with gr.Column(visible=False) as step2:
        gr.Markdown("## Step 2 of 3: Confirm each item", elem_classes="step-heading")
        status_md = gr.Markdown()
        groups, hints, dropdowns, radios, quicks = [], [], [], [], []
        for i in range(MAX_ITEMS):
            with gr.Group(visible=False, elem_classes="item-row") as group:
                hint = gr.HTML(elem_classes="item-hint", js_on_load=None)
                quick = gr.Radio([], label="Which one is it?", visible=False, elem_classes="quick-pick")
                dropdown = gr.Dropdown(ITEM_CHOICES, value=None, label="What it is", interactive=True)
                radio = gr.Radio([], label="Follow-up question", visible=False)
            groups.append(group)
            hints.append(hint)
            dropdowns.append(dropdown)
            radios.append(radio)
            quicks.append(quick)

    with gr.Column(visible=False) as step3:
        plan_btn = gr.Button("Make my trip plan", variant="primary", visible=False)
        gr.Markdown("## Step 3 of 3: Your trip", elem_classes="step-heading")
        plan_html = gr.HTML(PLAN_PLACEHOLDER, elem_id="plan", js_on_load=None)
        download_btn = gr.DownloadButton("Download trip checklist", visible=False, size="sm")

    with gr.Accordion("How DropDay works, sources, and what still needs checking", open=False):
        gr.Markdown(about_markdown())

    row_outputs = ([rows_state, status_md, plan_html] + groups + hints + dropdowns + radios + quicks
                   + [step2, step3, download_btn, plan_btn])
    suggest_btn.click(suggest_items, items_box, row_outputs)
    example_btn.click(lambda: EXAMPLE, None, items_box).then(suggest_items, items_box, row_outputs)
    add_btn.click(add_item, rows_state, row_outputs)
    # input = user-driven only (upload, camera capture, clear); clearing the box ourselves does not re-fire it
    photo_in.input(add_photo, [photo_in, rows_state], row_outputs + [photo_in])
    for i, (dropdown, radio, hint, quick) in enumerate(zip(dropdowns, radios, hints, quicks)):
        dropdown.input(lambda item, texts, i=i: (detail_update(item), chosen_hint(texts, i, item, None),
                                                 gr.update(value=None)),
                       [dropdown, rows_state], [radio, hint, quick])
        quick.input(lambda item, texts, i=i: (gr.update(value=item), detail_update(item),
                                              chosen_hint(texts, i, item, None)),
                    [quick, rows_state], [dropdown, radio, hint])
        radio.input(lambda detail, item, texts, i=i: chosen_hint(texts, i, item, detail),
                    [radio, dropdown, rows_state], hint)
    plan_inputs = [rows_state, town_state, day_dd] + dropdowns + radios
    plan_btn.click(make_plan, plan_inputs, plan_html).then(checklist_file, plan_inputs, download_btn)
    # Changing the town or the day re-plans an existing trip, so the same items can be compared:
    # same pile of stuff, two towns (or two days), two different plans.
    town_outputs = [town_state, town_note, town_pick]
    # always_last: a town or day entered while the previous one is still planning runs next, instead of
    # being dropped (Gradio's default), so the plan always matches the latest town in the box.
    latest = {"trigger_mode": "always_last"}
    for change in (town_box.submit(resolve_town, town_box, town_outputs, **latest),
                   town_box.blur(resolve_town, town_box, town_outputs, **latest),
                   town_pick.input(choose_town, town_pick, town_outputs, **latest),
                   day_dd.input(lambda: None, None, None, **latest)):
        change.then(refresh_plan, [plan_html] + plan_inputs, plan_html
                    ).then(refresh_checklist, [plan_html] + plan_inputs, download_btn)
    demo.load(lambda: gr.update(choices=day_choices()), None, day_dd)  # keep the day list current


if __name__ == "__main__":
    demo.launch(theme=THEME, css=CSS, js=JS)
