# External item lists (v7 and v8 model rounds)

These are real item names written by two city waste departments, not by DropDay's author. DropDay
uses them to test (and, for Toronto, train) the item suggester. The DropDay labels on each row are
DropDay's own, set by hand before any model was scored. See `experiments/v7/label_toronto.py` and
`experiments/v8/label_brisbane.py` for every decision.

| File | Source | License | Use |
|---|---|---|---|
| `raw/toronto_waste_wizard_2023-11-27.json` | City of Toronto Open Data, *Waste Wizard* (TOwaste app export, 2023-11-27) | Open Government Licence – Toronto | Raw copy |
| `toronto_v7_labeled.csv` | Same, with DropDay labels (`exclude` = too ambiguous to use) | Same | All decisions |
| `toronto_v7_train.csv`, `toronto_v7_test.csv` | 50/50 split by label (seed 2026) | Same | v7: train / test (test scored once). v8: both used for training |
| `raw/brisbane_what_goes_in_my_bin.json` | Brisbane City Council, *Waste and recycling – What goes in my bins* (data.gov.au) | CC BY 4.0 | Raw copy |
| `brisbane_v8_test.csv` | Same, with DropDay labels | CC BY 4.0 | v8 test only (scored once, never trained on) |

**Attribution:**
- Contains information licensed under the Open Government Licence – Toronto.
- Brisbane data © Brisbane City Council, licensed under CC BY 4.0
  (https://creativecommons.org/licenses/by/4.0/). Labels were added; item names unchanged.

**Fingerprints:** `LOCK_v7.txt` and `LOCK_v8.txt` hold the SHA-256 of each file, recorded before scoring.
