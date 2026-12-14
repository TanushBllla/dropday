"""The Part B summary counts exactly what's in the timing record (made-up rows, test only)."""
import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("summarize_part_b", ROOT / "scripts/summarize_part_b.py")
pb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pb)

ROWS = [
    ("P01", "A", "official", "600", "1", "no", "stopped"),
    ("P01", "B", "dropday", "95", "3", "yes", ""),
    ("P02", "A", "dropday", "121", "2", "yes", ""),
    ("P02", "B", "official", "300", "3", "yes", ""),
]


class PartBSummaryTest(unittest.TestCase):
    def test_template_columns_match(self):
        with open(ROOT / "volunteer/timing_template.csv", newline="") as f:
            header = next(csv.reader(f))
        self.assertEqual(header, ["participant_code", "list", "method", "seconds",
                                  "places_right_of_3", "shared_time_right", "notes"])

    def test_counts_medians_and_timeouts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "timing.csv"
            with open(path, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["participant_code", "list", "method", "seconds", "places_right_of_3",
                            "shared_time_right", "notes"])
                w.writerows(ROWS)
            summary = pb.summarize(pb.read_rows([path]))
        got = {s["method"]: s for s in summary}
        self.assertEqual((got["Official pages"]["people"], got["Official pages"]["places"]), (2, 4))
        self.assertEqual(got["Official pages"]["timeouts"], 1)
        self.assertEqual(got["Official pages"]["median"], 450)
        self.assertEqual((got["DropDay"]["places"], got["DropDay"]["time_ok"], got["DropDay"]["timeouts"]), (5, 2, 0))
        self.assertIn("| DropDay | 2 | 5 of 6 | 2 of 2 | 1:48 | 0 of 2 |", pb.table(summary))

    def test_no_rows_reports_nothing(self):
        self.assertEqual(pb.summarize([]), [])


if __name__ == "__main__":
    unittest.main()
