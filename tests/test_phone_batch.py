"""Phone-photo test plumbing: pass rules, locking, scoring once, metadata stripping, and the app only
using an approved photo model. Images here are generated; nothing measures real-photo accuracy."""
import csv
import hashlib
import importlib.util
import json
import shutil
import tempfile
import unittest
import unittest.mock
from pathlib import Path

from PIL import Image

import app
import photo
import train_photos
from tests.test_photo import fake_dataset

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("score_phone_batch", ROOT / "experiments/photo/score_phone_batch.py")
sb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sb)


def result(label, top, prefill, person="A", item="A-x"):
    return {"label": label, "top": top, "prefill": prefill, "score": 0.9, "person": person,
            "item_id": item, "photo_no": "A01"}


class GateRulesTest(unittest.TestCase):
    def good_batch(self):
        return [result(c, c, c != "spray_can") for c in sb.CLASSES for _ in range(6)] + \
               [result("out_of_scope", "laptop", False) for _ in range(6)]

    def test_clean_batch_passes(self):
        checks, passed = sb.gate(self.good_batch())
        self.assertTrue(passed, checks)

    def test_one_wrong_prefill_fails(self):
        rs = self.good_batch()
        rs[0] = result("laptop", "battery", True)
        self.assertFalse(sb.gate(rs)[0]["P1 no wrong pre-fills"])

    def test_out_of_scope_prefill_fails(self):
        rs = self.good_batch()
        rs[-1] = result("out_of_scope", "plastic_bags", True)
        self.assertFalse(sb.gate(rs)[0]["P2 no out-of-scope pre-fills"])

    def test_broken_class_and_low_coverage_fail(self):
        rs = [result(c, c if c != "paint" else "battery", False) for c in sb.CLASSES for _ in range(6)]
        checks, passed = sb.gate(rs)
        self.assertFalse(checks["P5 no broken class"])
        self.assertFalse(checks["P4 pre-fills 1/3+"])
        self.assertFalse(passed)

    def test_spray_can_is_never_prefilled(self):
        classes = sb.np.array(["battery", "spray_can"])
        self.assertFalse(sb.decide(classes, sb.np.array([0.02, 0.98]))["prefill"])

    def test_frozen_fingerprints_match_the_gate_document(self):
        doc = (ROOT / "results" / "phone_batch_gate.md").read_text(encoding="utf-8")
        for rel, digest in sb.MODELS.values():
            self.assertIn(digest, doc)
            if (ROOT / rel).exists():  # model files are local-only (git-ignored)
                self.assertEqual(hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), digest)


class BatchFlowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        raw = self.tmp / "raw"
        raw.mkdir()
        for n in range(3):
            exif = Image.Exif()
            exif[0x0110] = "SomePhone"
            Image.new("RGB", (60, 40), (40 * n, 90, 120)).save(raw / f"IMG_{9 - n}.jpg", exif=exif)
        self.batch = self.tmp / "batch"
        sb.prepare(raw, "A", self.batch)

    def write_manifest(self, labels):
        with open(self.batch / "manifest.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["photo_no", "file", "person", "item_id", "requested", "label", "angle",
                        "permission", "permission_note", "notes"])
            for n, label in enumerate(labels, start=1):
                w.writerow([f"A0{n}", f"images/A0{n}.jpg", "A", f"A-{label}", label, label, "1",
                            "consented", "test", ""])

    def test_prepare_numbers_in_name_order_and_drops_metadata(self):
        self.assertEqual(sorted(p.name for p in (self.batch / "images").iterdir()), ["A01.jpg", "A02.jpg", "A03.jpg"])
        with Image.open(self.batch / "images" / "A01.jpg") as im:
            self.assertEqual(dict(im.getexif()), {})
            self.assertEqual(im.getpixel((5, 5))[0], 80)  # IMG_7 (n=2) sorts first

    def test_lock_refuses_unsure_and_known_photos(self):
        self.write_manifest(["laptop", "unsure", "paint"])
        with unittest.mock.patch.object(sb, "known_hashes", return_value=set()):
            self.assertEqual(sb.lock(self.batch), 2)
        self.write_manifest(["laptop", "battery", "paint"])
        known = {hashlib.sha256((self.batch / "images" / "A02.jpg").read_bytes()).hexdigest()}
        with unittest.mock.patch.object(sb, "known_hashes", return_value=known):
            self.assertEqual(sb.lock(self.batch), 2)
        self.assertFalse((self.batch / "LOCK.txt").exists())

    def test_score_needs_lock_scores_once_and_notices_edits(self):
        fake = self.tmp / "fake"
        fake_dataset(fake)
        model = self.tmp / "model.joblib"
        train_photos.main(["--manifest", str(fake / "manifest.csv"), "--reference", str(fake / "ref"),
                           "--out-model", str(model), "--report", str(self.tmp / "r.md")])
        digest = hashlib.sha256(model.read_bytes()).hexdigest()
        report = self.tmp / "batch_report.md"
        self.write_manifest(["laptop", "battery", "out_of_scope"])
        with unittest.mock.patch.object(sb, "MODELS", {"Test model": (str(model), digest)}), \
                unittest.mock.patch.object(sb, "known_hashes", return_value=set()):
            self.assertEqual(sb.score(self.batch, report), 2)       # not locked yet
            self.assertEqual(sb.lock(self.batch), 0)
            (self.batch / "images" / "A01.jpg").write_bytes(b"edited")
            self.assertEqual(sb.score(self.batch, report), 2)       # changed after locking
            sb.prepare(self.tmp / "raw", "A", self.batch)
            self.assertEqual(sb.lock(self.batch), 0)
            self.assertEqual(sb.score(self.batch, report), 0)
            self.assertIn("Test model", report.read_text())
            self.assertEqual(sb.score(self.batch, report), 2)       # scored once


class AppUsesOnlyApprovedModelTest(unittest.TestCase):
    def test_app_starts_in_manual_mode(self):
        if not photo.ENABLED_PATH.exists():
            self.assertIsNone(app.PHOTO_MODEL)

    def test_enabled_record_must_match_the_file(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        fake_dataset(tmp / "data")
        model = tmp / "photo_model.joblib"
        train_photos.main(["--manifest", str(tmp / "data/manifest.csv"), "--reference", str(tmp / "ref"),
                           "--out-model", str(model), "--report", str(tmp / "r.md")])
        record = tmp / "photo_enabled.json"
        self.assertIsNone(photo.load_enabled_model(record))          # no record: manual
        record.write_text(json.dumps({"model_file": model.name, "sha256": "0" * 64}))
        self.assertIsNone(photo.load_enabled_model(record))          # wrong fingerprint: manual
        record.write_text(json.dumps({"model_file": model.name,
                                      "sha256": hashlib.sha256(model.read_bytes()).hexdigest()}))
        self.assertIsNotNone(photo.load_enabled_model(record))


if __name__ == "__main__":
    unittest.main()
