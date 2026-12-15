"""Evaluation files must not change after they were locked."""

import unittest

import evaluate


class LockedFileTests(unittest.TestCase):
    def setUp(self):
        self.locks = evaluate.locked_hashes()

    def test_seen_benchmarks_unchanged(self):
        for name in ("test.csv", "clarify_cases.csv"):
            self.assertEqual(evaluate.sha256(evaluate.DATA / name), self.locks[name], name)

    def test_authored_holdout_unchanged(self):
        for name in ("holdout_v2.csv", "holdout_clarify_v2.csv", "holdout_v3.csv", "holdout_clarify_v3.csv",
                     "holdout_v4.csv", "holdout_clarify_v4.csv", "holdout_v5.csv", "holdout_clarify_v5.csv",
                     "holdout_v6.csv", "holdout_clarify_v6.csv", "holdout_v9.csv"):
            self.assertEqual(evaluate.sha256(evaluate.DATA / name), self.locks[name], name)

    def test_v3_snapshot_unchanged(self):
        snapshot = evaluate.ROOT / "baseline" / "v3-2026-11-09"
        for line in (snapshot / "SHA256SUMS").read_text().splitlines():
            digest, name = line.split()
            self.assertEqual(evaluate.sha256(snapshot / name), digest, name)

    def test_v2_baseline_copy_unchanged(self):
        line = (evaluate.BASELINE_V2 / "SHA256SUMS").read_text().split()
        self.assertEqual(evaluate.sha256(evaluate.BASELINE_V2 / "train.csv"), line[0])

    def test_baseline_copy_unchanged(self):
        for name in ("train.csv", "test.csv", "clarify_cases.csv"):
            self.assertEqual(evaluate.sha256(evaluate.BASELINE / name), self.locks[name], name)


if __name__ == "__main__":
    unittest.main()
