"""Phone camera link: pairing codes, the in-memory photo queue, and the app handlers around it."""
import tempfile
import time
import unittest
import unittest.mock
from pathlib import Path

from PIL import Image

import app
import phone_link as phone


class PairingTest(unittest.TestCase):
    def test_only_a_known_code_can_send_and_each_photo_is_taken_once(self):
        code = phone.new_code()
        self.assertTrue(phone.known(code))
        self.assertFalse(phone.put("made-up-code", Image.new("RGB", (40, 30))))
        self.assertTrue(phone.put(code, Image.new("RGB", (3000, 2000))))
        self.assertEqual(phone.waiting(code), 1)
        img = phone.take(code)
        self.assertLessEqual(max(img.size), phone.MAX_SIDE)  # shrunk before it waits
        self.assertIsNone(phone.take(code))                  # gone from memory once taken

    def test_codes_expire_and_queues_are_capped(self):
        code = phone.new_code()
        for _ in range(phone.MAX_WAITING):
            self.assertTrue(phone.put(code, Image.new("RGB", (10, 10))))
        self.assertFalse(phone.put(code, Image.new("RGB", (10, 10))))
        with unittest.mock.patch.object(phone.time, "time", return_value=time.time() + phone.TTL + 1):
            self.assertFalse(phone.known(code))
            self.assertFalse(phone.put(code, Image.new("RGB", (10, 10))))

    def test_qr_code_is_an_inline_svg(self):
        svg = phone.qr_svg("http://192.168.1.2:7860/phone?pair=abc")
        self.assertTrue(svg.startswith("<svg"))


class PhoneAppTest(unittest.TestCase):
    N = app.MAX_ITEMS

    def test_a_phone_photo_becomes_an_editable_row(self):
        code = phone.new_code()
        tmp = Path(tempfile.mkdtemp())
        upload = tmp / "upload.jpg"
        Image.new("RGB", (120, 90), (60, 90, 170)).save(upload)
        msg, _, sent = app.send_phone_photo(str(upload), code, 0)
        self.assertFalse(upload.exists())                    # the phone's upload is deleted right away
        self.assertIn("Sent 1 photo", msg)
        self.assertEqual(sent, 1)
        self.assertIsInstance(app.phone_poll(code), float)   # the computer page sees a waiting photo
        fake = {"status": "sure", "ranked": [("paint", 0.9), ("battery", 0.05)], "preselect": "paint", "choices": []}
        with unittest.mock.patch.object(app.ph, "suggest", return_value=fake):
            out = app.pull_phone_photo(code, ["old towels"])
        self.assertEqual(out[0], ["old towels", "Photo 1"])
        self.assertEqual(out[3 + 2 * self.N + 1]["value"], "paint")   # suggested; the person still confirms
        self.assertIn("phone photo has already been deleted", out[1])
        self.assertEqual(phone.waiting(code), 0)

    def test_a_stale_link_says_so(self):
        tmp = Path(tempfile.mkdtemp())
        upload = tmp / "upload.jpg"
        Image.new("RGB", (60, 40)).save(upload)
        msg, _, sent = app.send_phone_photo(str(upload), "expired", 0)
        self.assertIn("expired", msg)
        self.assertEqual(sent, 0)
        request = unittest.mock.Mock(query_params={"pair": "expired"})
        self.assertIn("expired", app.phone_page_load(request)[1])


if __name__ == "__main__":
    unittest.main()
