# v7 selection, round 2 (2026-11-09T23:12)

Pool: 441 train.csv rows + 904 Toronto-train rows. Grouped 5-fold CV, seeds [42, 43, 44]. Toronto-test not read.

| Candidate | train.csv rows | Toronto supported | Toronto not supported | Selection score |
|---|---|---|---|---|
| v3 | 81.9% | 81.1% | 47.7% | 70.3% |
| emb C10 | 87.3% | 90.5% | 57.1% | 78.3% |
| emb C30 | 87.2% | 90.8% | 56.6% | 78.2% |
| emb+Tb C10 ws0.5 wu0.05 | 89.9% | 89.9% | 81.2% | 87.0% |
| emb+Tb C10 ws0.5 wu0.1 | 88.7% | 87.5% | 87.7% | 88.0% |
| emb+Tb C10 ws1.0 wu0.05 | 89.6% | 90.8% | 78.4% | 86.3% |
| emb+Tb C10 ws1.0 wu0.1 | 89.2% | 88.8% | 85.8% | 87.9% |
| emb+Tb C30 ws0.5 wu0.05 | 89.2% | 89.2% | 84.1% | 87.5% |
| emb+Tb C30 ws0.5 wu0.1 | 88.4% | 86.6% | 89.4% | 88.1% |
| emb+Tb C30 ws1.0 wu0.05 | 89.3% | 89.9% | 82.2% | 87.1% |
| emb+Tb C30 ws1.0 wu0.1 | 88.7% | 87.4% | 87.9% | 88.0% |
| hybrid+Tb C10 ws0.5 wu0.05 | 89.6% | 86.1% | 92.2% | 89.3% |
| hybrid+Tb C10 ws0.5 wu0.1 | 87.3% | 82.8% | 94.4% | 88.2% |
| hybrid+Tb C10 ws1.0 wu0.05 | 90.3% | 87.7% | 91.5% | 89.8% |
| hybrid+Tb C10 ws1.0 wu0.1 | 88.3% | 83.9% | 94.0% | 88.7% |
| hybrid+Tb C30 ws0.5 wu0.05 | 89.2% | 85.0% | 93.5% | 89.2% |
| hybrid+Tb C30 ws0.5 wu0.1 | 87.6% | 82.2% | 94.8% | 88.2% |
| hybrid+Tb C30 ws1.0 wu0.05 | 89.5% | 86.1% | 92.9% | 89.5% |
| hybrid+Tb C30 ws1.0 wu0.1 | 88.3% | 83.5% | 94.3% | 88.7% |

Eligible (train.csv rows within 1 point of v3's 81.9%): 19 of 19.
**Winner: hybrid+Tb C10 ws1.0 wu0.05** (score 89.8%).

Pre-fill rule: score >= 0.5, margin >= 0.3, look-alike margin 0.75, not-supported close-call margin 0.0, ambiguous words ask. CV: train.csv rows pre-filled 80.8% (95.0% right); Toronto rows pre-filled 86.4% (94.5% right).
For reference, v3 with its shipped rule in the same CV: train.csv rows pre-filled 65.2% (94.8% right).
