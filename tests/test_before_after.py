import unittest

from before_after import ASSETS, before_after


class BeforeAfterTest(unittest.TestCase):
    def test_both_pictures_ship_with_the_app(self):
        for name in ("before.jpg", "after.jpg"):
            self.assertTrue((ASSETS / name).is_file(), name)
            self.assertIn(f"gradio_api/file=assets/{name}", before_after())

    def test_slider_is_a_labelled_range_input(self):
        html = before_after()
        self.assertIn('type="range"', html)
        self.assertIn('aria-label="Before and after', html)
        self.assertEqual(html.count('role="img"'), 2)

    def test_says_the_pictures_are_ai_made(self):
        self.assertIn("Illustrations made with AI", before_after())


if __name__ == "__main__":
    unittest.main()
