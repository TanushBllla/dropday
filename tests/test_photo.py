"""Photo path checks. The images here are generated shapes, made only to exercise the code: they say
nothing about how well OneTrip recognizes real photos, and no model trained here is kept."""
import csv
import random
import shutil
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import app
import photo
import train_photos

ROOT = Path(__file__).resolve().parent.parent
COLORS = {"laptop": (40, 40, 45), "plastic_bags": (235, 235, 230), "cardboard_paper": (170, 120, 70),
          "paint": (60, 90, 170), "battery": (200, 160, 30), "spray_can": (190, 40, 40),
          "textiles": (120, 60, 140)}
SOURCES = ["phone_a", "phone_b", "phone_c"]


def fake_dataset(root, items_per_class=4, photos_per_item=4, sources=SOURCES):
    """Synthetic photos: one colored shape per class on a background that varies by source."""
    rng = random.Random(0)
    (root / "images").mkdir(parents=True)
    rows = []
    for cls, color in COLORS.items():
        for k in range(items_per_class):
            source = sources[k % len(sources)]
            for j in range(photos_per_item):
                bg = tuple(rng.randint(90, 160) + 20 * sources.index(source) for _ in range(3))
                img = Image.new("RGB", (160, 120), bg)
                d = ImageDraw.Draw(img)
                x, y = rng.randint(10, 40), rng.randint(10, 30)
                jitter = tuple(max(0, min(255, c + rng.randint(-15, 15))) for c in color)
                (d.ellipse if cls in ("paint", "spray_can", "battery") else d.rectangle)(
                    [x, y, x + rng.randint(70, 100), y + rng.randint(60, 80)], fill=jitter)
                name = f"images/{cls}_{k}_{j}.jpg"
                img.save(root / name, quality=90)
                rows.append({"file": name, "label": cls, "item_id": f"{cls}_{k}", "source": source,
                             "permission": "own_photo", "permission_note": "synthetic test image",
                             "camera": "", "lighting": "", "background": "", "notes": ""})
    write_manifest(root / "manifest.csv", rows)
    return rows


def write_manifest(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=train_photos.COLUMNS)
        w.writeheader()
        w.writerows(rows)


class PhotoTrainingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def run_trainer(self, *extra):
        return train_photos.main(["--manifest", str(self.tmp / "manifest.csv"), "--reference", str(self.tmp / "reference"),
                                  "--out-model", str(self.tmp / "model.joblib"), "--report", str(self.tmp / "report.md"),
                                  *extra])

    def test_no_manifest_trains_nothing(self):
        self.assertEqual(self.run_trainer(), 2)
        self.assertFalse((self.tmp / "model.joblib").exists())
        self.assertIn("not trained", (self.tmp / "report.md").read_text())

    def test_too_little_data_says_what_is_missing(self):
        fake_dataset(self.tmp, items_per_class=2, photos_per_item=2)
        self.assertEqual(self.run_trainer(), 2)
        report = (self.tmp / "report.md").read_text()
        self.assertIn("need at least 12", report)
        self.assertIn("different physical items (need at least 3)", report)
        self.assertFalse((self.tmp / "model.joblib").exists())

    def test_rejects_missing_permission_and_reference_photos(self):
        rows = fake_dataset(self.tmp)
        rows[0]["permission"] = ""
        rows[1]["permission_note"] = ""
        write_manifest(self.tmp / "manifest.csv", rows)
        (self.tmp / "reference").mkdir()
        shutil.copy(self.tmp / rows[2]["file"], self.tmp / "reference" / "ref_03.jpg")  # same file, other name
        usable, rejected = train_photos.read_manifest(self.tmp / "manifest.csv", self.tmp / "reference")
        reasons = {f: why for _, f, why in rejected}
        self.assertIn("permission must be", reasons[rows[0]["file"]])
        self.assertIn("permission_note is required", reasons[rows[1]["file"]])
        self.assertIn("volunteer reference photo", reasons[rows[2]["file"]])
        self.assertEqual(len(usable), len(rows) - 3)

    def test_splits_never_share_an_item_or_a_source(self):
        rows, _ = train_photos.read_manifest(self.tmp / "manifest.csv", self.tmp / "reference") \
            if fake_dataset(self.tmp) else (None, None)
        train_photos.assign_splits(rows, "item+source")
        for key in ("item_id", "source"):
            where = {}
            for r in rows:
                where.setdefault(r[key], set()).add(r["split"])
            self.assertTrue(all(len(s) == 1 for s in where.values()), key)
        self.assertEqual({r["split"] for r in rows}, {"train", "val", "test"})

    def test_trains_reports_and_the_app_uses_it(self):
        fake_dataset(self.tmp)
        self.assertEqual(self.run_trainer(), 0)
        report = (self.tmp / "report.md").read_text()
        self.assertIn("Results (test split, scored once)", report)
        self.assertIn("Every test error", report)
        bundle = photo.load_model(self.tmp / "model.joblib")
        self.assertIsNotNone(bundle)
        # Suggestions stay suggestions: spray cans always ask; nothing is final without the person.
        spray = photo.suggest(bundle, photo.load_image(self.tmp / "images/spray_can_0_0.jpg"))
        if spray["ranked"][0][0] == "spray_can":
            self.assertIsNone(spray["preselect"])
            self.assertEqual(spray["choices"], photo.SPRAY_CHOICES)


class PhotoAppTest(unittest.TestCase):
    N = app.MAX_ITEMS

    def setUp(self):   # the multi-item detector is tested in test_detect.py; keep these to one model
        patcher = unittest.mock.patch.object(app.dt, "available", return_value=False)
        patcher.start()
        self.addCleanup(patcher.stop)

    def several(self, texts):
        rows = [{"status": "sure", "ranked": [("laptop", 0.9)], "preselect": "laptop", "choices": [], "count": 1},
                {"status": "sure", "ranked": [("tires", 0.7)], "preselect": "tires", "choices": [], "count": 2},
                {"status": "unsure", "ranked": [("paint", 0.4)], "preselect": None, "choices": ["paint", "not_supported"],
                 "count": 1}]
        with unittest.mock.patch.object(app.dt, "suggest", return_value=rows):
            return app.add_photo(str(self.upload()), texts)

    def test_one_photo_can_add_a_row_for_each_kind_of_item(self):
        out = self.several(["old paint"])
        self.assertEqual(out[0], ["old paint", "Photo 1, item 1", "Photo 1, item 2", "Photo 1, item 3"])
        self.assertEqual([out[3 + 2 * self.N + i]["value"] for i in (1, 2, 3)], ["laptop", "tires", None])
        self.assertIn("about 2 of these", out[3 + self.N + 2]["value"])
        self.assertIn("saw 3 kinds of items", out[1])

    def test_rows_that_dont_fit_are_reported(self):
        out = self.several([f"item {k}" for k in range(self.N - 1)])
        self.assertEqual(len(out[0]), self.N)
        self.assertIn("2 more items in the photo didn't fit", out[1])

    def upload(self, color=(40, 40, 45)):
        tmp = Path(tempfile.mkdtemp())
        path = tmp / "upload.jpg"
        Image.new("RGB", (120, 90), color).save(path)
        return path

    def test_no_model_adds_an_editable_row_and_deletes_the_upload(self):
        path = self.upload()
        with unittest.mock.patch.object(app, "PHOTO_MODEL", None):
            out = app.add_photo(str(path), ["a dead Chromebook"])
        self.assertFalse(path.exists())                    # upload deleted after reading
        self.assertEqual(out[0], ["a dead Chromebook", "Photo 1"])
        hint = out[3 + self.N + 1]["value"]
        self.assertIn("aren't turned on yet", hint)
        self.assertIsNone(out[3 + 2 * self.N + 1]["value"])  # nothing pre-filled
        self.assertIsNone(out[-1]["value"])                # photo box cleared

    def test_sure_paint_prefills_but_still_asks_the_type(self):
        path = self.upload()
        fake = {"status": "sure", "ranked": [("paint", 0.9), ("battery", 0.05)], "preselect": "paint", "choices": []}
        with unittest.mock.patch.object(app.ph, "suggest", return_value=fake):
            out = app.add_photo(str(path), [])
        self.assertEqual(out[3 + 2 * self.N]["value"], "paint")
        self.assertTrue(out[3 + 3 * self.N]["visible"])    # "What kind of paint is it?"
        self.assertIn("can't show the type", out[3 + self.N]["value"])
        plan = app.make_plan(out[0], app.CHESTERFIELD, "", "paint", *[None] * (self.N - 1),
                             "Oil-based", *[None] * (self.N - 1))
        self.assertIn("Household Hazardous Waste", plan)  # town rules decide the trip

    def test_spray_can_always_asks(self):
        path = self.upload()
        fake = {"status": "spray_can", "ranked": [("spray_can", 0.95), ("paint", 0.03)], "preselect": None,
                "choices": photo.SPRAY_CHOICES}
        with unittest.mock.patch.object(app.ph, "suggest", return_value=fake):
            out = app.add_photo(str(path), [])
        self.assertIsNone(out[3 + 2 * self.N]["value"])
        self.assertIn("whether it's empty", out[3 + self.N]["value"])
        self.assertEqual([c[1] for c in out[3 + 4 * self.N]["choices"]], photo.SPRAY_CHOICES)

    def test_unreadable_file_is_deleted_and_explained(self):
        tmp = Path(tempfile.mkdtemp())
        bad = tmp / "upload.jpg"
        bad.write_bytes(b"not an image")
        out = app.add_photo(str(bad), [])
        self.assertFalse(bad.exists())
        self.assertIn("couldn't open that photo", out[1])

    def test_mobilenet_bundles_load_and_use_their_own_features(self):
        import joblib
        tmp = Path(tempfile.mkdtemp())
        for version in (photo.FEATURE_VERSION, photo.MOBILENET_VERSION):
            joblib.dump({"model": None, "feature_version": version}, tmp / "m.joblib")
            self.assertIsNotNone(photo.load_model(tmp / "m.joblib"))
        joblib.dump({"model": None, "feature_version": "something-else"}, tmp / "m.joblib")
        self.assertIsNone(photo.load_model(tmp / "m.joblib"))
        img = Image.new("RGB", (80, 60), (10, 20, 30))
        with unittest.mock.patch.object(photo, "mobilenet_features", return_value=np.ones(3)) as mn:
            self.assertEqual(photo.vectorize({"feature_version": photo.MOBILENET_VERSION}, img).tolist(), [1, 1, 1])
            self.assertEqual(photo.vectorize({"feature_version": photo.FEATURE_VERSION}, img).shape,
                             photo.features(img).shape)
            mn.assert_called_once()

    def test_photo_on_is_labelled_as_still_in_testing(self):
        with unittest.mock.patch.object(app, "PHOTO_MODEL", {"feature_version": photo.MOBILENET_VERSION}):
            self.assertIn("still in testing", app.photo_readiness())
            self.assertIn("hasn't been tested on phone photos", app.photo_readiness())
            self.assertIn("tested on phone photos yet", app.about_markdown())

    def test_features_are_fixed_length(self):
        a = photo.features(Image.new("RGB", (300, 200), (10, 20, 30)))
        b = photo.features(Image.new("RGB", (50, 80), (200, 20, 30)))
        self.assertEqual(a.shape, b.shape)
        self.assertTrue(np.isfinite(a).all())


class VolunteerReplyStaysOutTest(unittest.TestCase):
    def test_provisional_reply_is_not_in_training_or_evaluation(self):
        files = [*(ROOT / "data").glob("*.csv"), *(ROOT / "experiments").rglob("*.csv")]
        for f in files:
            self.assertNotIn("polytene", f.read_text(encoding="utf-8").lower(), f.name)


if __name__ == "__main__":
    unittest.main()
