"""The before/after slider on DropDay's front page: one pile thrown out together, then the same pile sorted for a trip.

The two pictures (assets/before.jpg, assets/after.jpg) are AI-generated illustrations made for this project in
Figma, not photos of a real place. They show the app's own example pile (a Chromebook, plastic bags, half a can of
paint, old towels). They make no claim of their own; the plan itself always comes from the official rules.
"""

from pathlib import Path

ASSETS = Path(__file__).parent / "assets"
# Gradio serves files under gr.set_static_paths at this route; the page has <base href="./">, so it stays relative.
SRC = "gradio_api/file=assets/{}"


def before_after():
    """The slider: it opens mostly on the before picture, and sliding right sweeps in the after. A real range input
    drives it (arrow keys, Home/End, drag), so it works without a mouse; the page script moves the divide when the
    value changes (see the 'ba-range' listener)."""
    img = '<img src="{src}" alt="" width="1280" height="720" decoding="async" draggable="false">'
    return ('<section class="ba" aria-labelledby="ba-h">'
            '<p class="eyebrow" aria-hidden="true">Before and after</p>'
            '<h2 id="ba-h" class="ba-h">One pile, sorted into one trip.</h2>'
            '<div class="ba-stage" style="--pos:14%">'
            '<div class="ba-before" role="img" aria-label="Before: an overflowing trash can at the curb with a laptop, '
            'towels and plastic bags stuffed in together, and a tipped-over paint can leaking onto the street.">'
            + img.format(src=SRC.format("before.jpg")) + '</div>'
            '<div class="ba-after" role="img" aria-label="After: the same curb, cleaned up. The trash can is closed, and '
            'the laptop, folded towels and bags sit in one box, with the sealed paint can in its own box, ready for the '
            'trip.">' + img.format(src=SRC.format("after.jpg")) + '</div>'
            '<span class="ba-tag ba-tag-after" aria-hidden="true">After</span>'
            '<span class="ba-tag ba-tag-before" aria-hidden="true">Before</span>'
            '<span class="ba-handle" aria-hidden="true"></span>'
            '<input class="ba-range" type="range" min="0" max="100" value="14" step="1" '
            'aria-label="Before and after: slide right to show the after picture" aria-valuetext="14% after">'
            '</div>'
            '<div class="ba-cap"><p><strong>Before.</strong> One can for everything, and no idea what goes where.</p>'
            '<p><strong>After.</strong> Each thing confirmed, then sorted into stops with hours and what to bring.</p></div>'
            '<p class="ba-note">Illustrations made with AI for this page.</p>'
            '</section>')
