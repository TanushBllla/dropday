# Baseline v1 (frozen 2026-11-08)

A read-only copy of DropDay's first model, kept so later versions can be compared fairly.

- `train.csv`: the 275 original synthetic starter training phrases (25 per label, 11 labels).
- `test.csv`, `clarify_cases.csv`: the original evaluation sets. The live copies in `data/` must stay identical (see `SHA256SUMS`).
- `model_v1.py.txt`: the model code at this point. Settings: word 1–2 gram + character 2–4 gram TF-IDF, logistic regression C=10, pre-select if top score >= 0.5.
- `evaluation.md`: the baseline report, reproduced on 2026-11-08 before any changes:
  model 80/89 top-choice correct, keyword baseline 66/89, model pre-selected 67/89 and 64 of those were right,
  13/15 ambiguous or unsupported inputs handled safely (failed: "notebook", "bags").

Don't edit files in this folder.
