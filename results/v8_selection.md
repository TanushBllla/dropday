# v8 selection (2026-11-09T23:16)

Pool: 441 train.csv rows + 1809 Toronto rows. Grouped 5-fold CV, seeds [42, 43, 44]. Brisbane not read.

| Candidate | train.csv rows | Toronto supported | Toronto not supported | Score |
|---|---|---|---|---|
| v3 | 82.0% | 78.3% | 46.7% | 69.0% |
| hybrid+T C10 ws0.5 wu0.03 | 91.6% | 89.1% | 91.9% | 90.9% |
| hybrid+T C10 ws0.5 wu0.05 | 90.9% | 87.3% | 93.9% | 90.7% |
| hybrid+T C10 ws1.0 wu0.03 | 91.9% | 89.8% | 90.8% | 90.8% |
| hybrid+T C10 ws1.0 wu0.05 | 91.4% | 88.3% | 93.0% | 90.9% |

Winner: **hybrid+T C10 ws1.0 wu0.05** (score 90.9%). v3 pre-fills 65.9% of train.csv rows in this CV.

Rule: {"min_score": 0.8, "min_margin": 0.0, "pair_margin": 0.75, "ambiguous_terms": true, "extra_pairs": [["battery", "electronics"], ["battery", "laptop"]], "unsupported_margin": 0.0, "split_multi": true, "split_guard": true, "aerosol_check": true, "extra_terms": true}. CV: train.csv rows pre-filled 68.9% (97.9% right, 19 wrong over 3 seeds); Toronto rows 67.0% (97.2% right).
