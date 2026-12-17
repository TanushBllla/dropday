"""Town-or-ZIP lookup (New Jersey, no street addresses)."""

import unittest

import places as pl
import rules as rl

CHESTERFIELD, OLD_BRIDGE = "3400512670", "3402354705"


class SearchTests(unittest.TestCase):
    def test_zip_with_one_main_town(self):
        for zip_code, town in [("08515", CHESTERFIELD), ("08857", OLD_BRIDGE)]:
            self.assertEqual(pl.search(zip_code), {"status": "found", "candidates": [town]})

    def test_zip_split_across_towns_asks(self):
        result = pl.search("08060")
        self.assertEqual(result["status"], "ambiguous")
        labels = [pl.label(g) for g in result["candidates"]]
        self.assertEqual(labels[0], "Westampton Township, Burlington County")  # largest land share first
        self.assertNotIn("Hainesport Township, Burlington County", labels)  # a 0.01% sliver isn't offered

    def test_repeated_town_names_ask_for_the_county(self):
        for name in ["Lawrence Township", "Ocean Township"]:
            result = pl.search(f"{name}, NJ")
            self.assertEqual(result["status"], "ambiguous", name)
            counties = {pl.TOWNS[g]["county"] for g in result["candidates"]}
            self.assertEqual(len(counties), 2, name)

    def test_names_match_without_the_town_type(self):
        self.assertEqual(pl.search("old bridge")["candidates"], [OLD_BRIDGE])
        self.assertEqual(pl.search("Chesterfield Twp, NJ")["candidates"], [CHESTERFIELD])

    def test_no_match_and_empty(self):
        self.assertEqual(pl.search("Hogwarts")["status"], "none")
        self.assertEqual(pl.search("99999")["status"], "none")
        self.assertEqual(pl.search("  ")["status"], "empty")


class DirectoryTests(unittest.TestCase):
    def test_all_21_counties_have_an_official_fallback(self):
        counties = pl.STATEWIDE["counties"]
        self.assertEqual(len(counties), 21)
        for name, info in counties.items():
            self.assertTrue(info["recycle_coach_url"].startswith("https://dep.nj.gov/dshw/rhwm/recycle-coach/"), name)
            self.assertTrue(info["coordinator_agency"], name)
        self.assertEqual({row["county"] for row in pl.TOWNS.values() if row["state"] == "NJ"}, set(counties))

    def test_verified_towns_have_rules_files(self):
        for geoid, name in pl.STATEWIDE["verified_towns"].items():
            rules = rl.load(rl.DATA / name)
            self.assertEqual(rules["town"]["geoid"], geoid)
            self.assertEqual(pl.TOWNS[geoid]["county"], rules["town"]["county"])

    def test_labels(self):
        self.assertEqual(pl.label(OLD_BRIDGE), "Old Bridge Township, Middlesex County")
        self.assertTrue(pl.is_verified(CHESTERFIELD))
        self.assertFalse(pl.is_verified("3402129310"))  # Hamilton Township, Mercer: its site blocked our readers


if __name__ == "__main__":
    unittest.main()
