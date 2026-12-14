"""Retake the dated fallback screenshots for the demo (see DEMO.md, "After Dec 12").

Usage (the app must be running on port 7860):
    python scripts/capture_demo_fallback.py docs/screenshots/demo-fallback-YYYY-MM-DD

It runs the demo pile in the real page, in headless Chrome, for Sat, Dec 12: the clarification,
Chesterfield's plan, the two towns side by side, Old Bridge's plan and its unplaced bags, and a
directory-only town. Every picture gets a caption strip with the capture date.

Nothing is saved unless the page shows the numbers DEMO.md expects (EXPECT below). If the rules
or the page change, this stops and says what it saw instead of saving mislabeled pictures.
"""
import io
import sys
import time
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
from headless import Page  # noqa: E402

PILE = "a dead Chromebook\nthe plastic bags my groceries came in\nhalf a can of paint\nbags"
VISIT = "Sat, Dec 12"   # the last Old Bridge paint day on file for 2026
EXPECT = {
    "Chesterfield Township": ("2 stops", "4 of 4 items placed"),
    "Old Bridge Township": ("1 stop", "2 of 4 items placed"),
}
DIRECTORY_ZIP, DIRECTORY_TOWN = "08648", "Lawrence Township, Mercer County"
MARGIN = 24   # page background kept at the left and right of each picture
EDGE = 12     # and above and below it

out_dir = Path(sys.argv[1])
captured = date.today()
stamp = f"{captured:%a, %b} {captured.day}, {captured.year}"
frames = []  # (file name, PNG bytes, caption) - written only if every check passes


def fail(message):
    page.close()
    sys.exit(f"Nothing saved. {message}")


def expect(condition, message):
    if not condition:
        fail(message)


def settle():
    """Let 160 ms effects finish and take the text cursor out of the picture."""
    page.js("document.activeElement && document.activeElement.blur()")
    time.sleep(0.7)


def frame(name, top, bottom, caption, below=EDGE):
    """A picture of the content column from the top of one element to the bottom of another.
    EDGE is smaller than the gap between blocks, so the neighbours above and below stay out."""
    settle()
    column = page.box("#items")
    a, b = page.box(top), page.box(bottom)
    clip = {"x": column["left"] - MARGIN, "y": a["top"] - EDGE,
            "width": column["right"] - column["left"] + 2 * MARGIN, "height": b["bottom"] - a["top"] + EDGE + below}
    frames.append((name, page.capture(clip), caption))


def whole_page(name, caption):
    settle()
    frames.append((name, page.capture(), caption))


def plan_facts():
    return page.text("#plan .trip-where"), page.text("#plan .sign h2"), page.text("#plan .coverage")


def check_plan(town):
    stops, placed = EXPECT[town]
    where, title, coverage = plan_facts()
    expect(town in where and title == f"Your trip for {VISIT}: {stops}" and placed in coverage,
           f"Expected {town}: {stops}, {placed} on {VISIT}. The page shows: {where!r}, {title!r}, {coverage!r}.")


def with_caption(png, caption):
    """Add a plain strip under the picture saying when it was captured."""
    shot = Image.open(io.BytesIO(png)).convert("RGB")
    size = 26  # the pictures are 2x, so this reads as 13 px
    font = None
    for path in ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc",
                 "/Library/Fonts/Arial.ttf"):
        try:
            font = ImageFont.truetype(path, size)
            break
        except OSError:
            continue
    font = font or ImageFont.load_default()
    strip = 64
    out = Image.new("RGB", (shot.width, shot.height + strip), "#E7E2D6")
    out.paste(shot, (0, 0))
    ImageDraw.Draw(out).text((2 * MARGIN, shot.height + (strip - size) // 2 - 2), caption, fill="#20241E", font=font)
    return out


page = Page("http://127.0.0.1:7860/?__theme=light")
try:
    page.wait("document.querySelector('#suggest-btn') && document.querySelector('#town input')", "the page")
    time.sleep(1.5)
    expect("Chesterfield Township" in page.text("#town-note"), "The page didn't start on Chesterfield Township.")

    # The pile, exactly as DEMO.md has it.
    page.type_into("#items textarea", PILE)
    page.click("document.querySelector('#suggest-btn')")
    page.wait("document.querySelectorAll(':not(.item-row) > .item-row[id]').length === 4", "four item rows")
    page.wait("document.querySelector('#review-line .review')", "the review line")
    expect("2 items still need an answer" in page.text("#review-line"),
           f"Expected two items to need an answer. The page shows: {page.text('#review-line')!r}.")
    plan_for = f"Captured from the local DropDay app on {stamp}."
    frame("1-clarification-bags-and-paint", "#row-2", "#row-3", plan_for)

    # One clarification and one detail, then the visit day.
    page.click("[...document.querySelectorAll('#row-3 .quick-pick label')].find(l => l.innerText.trim() === 'Plastic bags')")
    page.wait("document.querySelector('#row-3 .status-ok')", "the bags row to be ready")
    page.click("[...document.querySelectorAll('#row-2 .detail-q label')].find(l => l.innerText.trim() === 'Oil-based')")
    page.wait("document.querySelector('#row-2 .status-ok')", "the paint row to be ready")
    page.wait("document.querySelector('#review-line .review-ok')", "all items ready")
    page.type_into("#day input", "Dec 12")
    time.sleep(0.4)
    page.enter()
    page.wait(f"document.querySelector('#day input').value === '{VISIT}'", f"the visit day {VISIT}")

    # Chesterfield.
    page.click("document.querySelector('#plan-btn')")
    page.wait(f"document.querySelector('#plan .trip-day') && document.querySelector('#plan .trip-day').innerText.includes('{VISIT}')",
              "Chesterfield's plan")
    check_plan("Chesterfield Township")
    page.click("[...document.querySelectorAll('#plan .stop')][0].querySelector('details.fold:not([open]) summary')")
    caption = f"Captured from the local DropDay app on {stamp}. Trip planned for {VISIT}, 2026."
    frame("2-chesterfield-dec12-2-stops-4-of-4-with-source", "#plan .sign", "#plan .stop", caption, below=0)  # Stop 2 starts right under Stop 1
    whole_page("full-chesterfield-dec12", caption)

    # Same pile, two towns, side by side.
    page.click("document.querySelector('#compare-btn')")
    page.wait("document.querySelectorAll('#compare-result .cmp-col').length === 2", "the side-by-side comparison")
    columns = page.js("[...document.querySelectorAll('#compare-result .cmp-col')].map(c => c.innerText)")
    for column, (town, (stops, placed)) in zip(columns, EXPECT.items()):
        expect(town in column and stops in column and placed in column,
               f"Expected the comparison to show {town}: {stops}, {placed}. It shows: {column!r}.")
    expect("Needs checking" in columns[1] and columns[1].count("bags") == 2,
           f"Expected both bag lines under Needs checking for Old Bridge. It shows: {columns[1]!r}.")
    frame("3-two-towns-side-by-side-dec12", ".compare-box", ".compare-box", caption)

    # Old Bridge.
    page.click("[...document.querySelectorAll('.compare-box button')].find(b => b.innerText.includes('full plan'))")
    page.wait("document.querySelector('#plan .trip-where').innerText.includes('Old Bridge Township')", "Old Bridge's plan")
    time.sleep(1.0)  # the page scrolls to the new plan
    check_plan("Old Bridge Township")
    frame("4-old-bridge-dec12-1-stop-2-of-4", "#plan .sign", "#plan .stop", caption)
    page.wait("document.querySelector('#plan .check-first')", "Old Bridge's Needs checking block")
    unplaced = page.text("#plan .check-first")
    expect(unplaced.count("Plastic bags") >= 2 and "(732) 721-5600" in unplaced,
           f"Expected both bag lines and the township's phone number under Needs checking. It shows: {unplaced!r}.")
    page.click("document.querySelector('#plan .check-first details.fold summary')")
    frame("5-old-bridge-dec12-bags-need-checking", "#plan .check-first", "#plan .check-first", caption)
    whole_page("full-old-bridge-dec12", caption)

    # A town DropDay hasn't verified.
    page.type_into("#town input", DIRECTORY_ZIP)
    time.sleep(0.4)
    page.enter()
    page.wait("document.querySelector('#town-note').innerText.includes('Directory only')", "the directory-only note")
    page.wait("document.querySelector('#plan .sign-dir')", "the directory-only result")
    expect(DIRECTORY_TOWN in page.text("#plan .trip-where"),
           f"Expected {DIRECTORY_ZIP} to be {DIRECTORY_TOWN}. The page shows: {page.text('#plan .trip-where')!r}.")
    expect(page.js("document.querySelector('#plan .stop') === null && document.querySelector('#plan .visit-time') === null"),
           "A directory-only town showed a stop or hours.")
    frame("6-lawrence-mercer-directory-only", "#plan .trip", "#plan .trip", plan_for)
finally:
    page.close()

out_dir.mkdir(parents=True, exist_ok=True)
for name, png, caption in frames:
    picture = with_caption(png, caption)
    picture.save(out_dir / f"{name}.jpg", "JPEG", quality=88, optimize=True)
    print(f"{name}.jpg  {picture.width}x{picture.height}")
print(f"Saved {len(frames)} pictures to {out_dir}. Captured {stamp}.")
