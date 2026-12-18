"""The page motion: its files ship with the app, load in order from this computer, and never hide anything themselves."""
import re
import unittest

from fastapi.testclient import TestClient

import app


class MotionTest(unittest.TestCase):
    NAMES = ["vendor/gsap.min.js", "vendor/ScrollTrigger.min.js", "motion.js"]

    def test_scripts_load_in_order_from_this_app(self):
        urls = re.findall(r"gradio_api/file=static/([^?']+)\?v=\d+", app.HEAD)
        self.assertEqual(urls, self.NAMES)  # GSAP, then its plugin, then our code
        self.assertIn("s.async=false", app.HEAD)  # keeps that order

    def test_reduced_motion_loads_no_scripts(self):
        loader = app.motion_loader()
        self.assertLess(loader.index("prefers-reduced-motion: reduce"), loader.index("createElement"))

    def test_scripts_are_served(self):
        import gradio as gr
        client = TestClient(gr.routes.App.create_app(app.demo))
        for name in self.NAMES:
            reply = client.get(f"/gradio_api/file=static/{name}")
            self.assertEqual(reply.status_code, 200, name)
            self.assertIn("javascript", reply.headers["content-type"], name)

    def test_vendor_files_keep_their_licence(self):
        for name in self.NAMES[:2]:
            self.assertIn("@license", (app.STATIC / name).read_text(encoding="utf-8")[:400], name)

    def test_hero_picture_is_decoration_only(self):
        stage = app.hero_stage()
        self.assertTrue(stage.startswith('<div class="mast-stage" aria-hidden="true">'))
        self.assertEqual(re.sub(r"<[^>]+>", "", stage).strip(), "")  # no words
        self.assertNotIn(" id=", stage)
        self.assertIn(stage, app.masthead())

    def test_nothing_is_hidden_until_the_script_is_ready(self):
        hiding = [line for line in app.CSS.splitlines() if "[data-enter]" in line]
        self.assertEqual(len(hiding), 1)
        self.assertTrue(hiding[0].startswith("html.m-armed"))  # a class only motion.js adds
        code = (app.STATIC / "motion.js").read_text(encoding="utf-8")
        self.assertLess(code.index("if (!window.gsap || !window.ScrollTrigger) return"), code.index("classList.add('m-armed')"))
        self.assertIn("setTimeout(disarm, 3000)", code)

    def test_scroll_text_never_edits_the_page_and_stops_while_typing(self):
        code = (app.STATIC / "motion.js").read_text(encoding="utf-8")
        ink = code[code.index("function ink()"):code.index("function product()")]
        self.assertIn("if (!window.Highlight || !CSS.highlights) return", ink)  # other browsers just show the text
        self.assertIn("const goal = moving && !printing && !calm.matches && !typing() ? 1 : 0", ink)  # settles when the page stops
        for edit in ("innerHTML", "textContent =", "classList", "replaceWith"):
            self.assertNotIn(edit, ink.replace("style.textContent =", ""))

    def test_hero_button_moves_within_the_page(self):
        self.assertIn(".mast-go a", app.JS)  # a plain "#town" link would reload the page


if __name__ == "__main__":
    unittest.main()
