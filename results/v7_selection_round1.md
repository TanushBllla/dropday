# v7 selection (2026-11-09T23:09)

Pool: 441 train.csv rows + 904 Toronto-train rows. Grouped 5-fold CV, seeds [42, 43, 44]. Toronto-test not read.

| Candidate | train.csv rows | Toronto supported | Toronto not supported | Selection score |
|---|---|---|---|---|
| v3 | 81.9% | 81.1% | 47.7% | 70.3% |
| tfidf+T w0.25 | 77.6% | 64.3% | 97.6% | 79.8% |
| tfidf+T w0.5 | 77.6% | 64.7% | 97.6% | 79.9% |
| tfidf+T w1.0 | 76.9% | 64.7% | 97.4% | 79.6% |
| emb C3 | 87.2% | 88.5% | 56.9% | 77.5% |
| emb+T C3 w0.25 | 81.9% | 74.4% | 94.2% | 83.5% |
| emb+T C3 w0.5 | 79.6% | 71.4% | 95.7% | 82.2% |
| emb+T C3 w1.0 | 77.6% | 70.7% | 96.7% | 81.7% |
| emb C10 | 87.3% | 90.5% | 57.1% | 78.3% |
| emb+T C10 w0.25 | 84.8% | 79.1% | 94.0% | 86.0% |
| emb+T C10 w0.5 | 83.5% | 76.2% | 95.3% | 85.0% |
| emb+T C10 w1.0 | 82.3% | 75.5% | 95.8% | 84.5% |
| emb C30 | 87.2% | 90.8% | 56.6% | 78.2% |
| emb+T C30 w0.25 | 86.2% | 80.8% | 94.1% | 87.0% |
| emb+T C30 w0.5 | 84.7% | 78.9% | 95.1% | 86.3% |
| emb+T C30 w1.0 | 83.7% | 77.7% | 95.4% | 85.6% |
| hybrid+T w0.25 | 85.4% | 77.8% | 96.8% | 86.7% |
| hybrid+T w0.5 | 84.6% | 77.8% | 97.2% | 86.5% |
| hybrid+T w1.0 | 84.2% | 76.9% | 97.6% | 86.2% |

Eligible (train.csv rows within 1 point of v3's 81.9%): 14 of 19.
**Winner: emb+T C30 w0.25** (score 87.0%).

No pre-fill rule reached 95% on both row types; the round stops here (v3 stays).
