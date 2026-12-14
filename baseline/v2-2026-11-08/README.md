# Baseline v2 (frozen 2026-11-09)

The model DropDay shipped after the first retraining, kept so v3 can be compared fairly.

- `train.csv`: 371 synthetic starter phrases (275 v1 + 96 gap-fill).
- `model_config.json`: settings (v1 features, C=10) and pre-fill rule (score >= 0.55, ambiguous words ask).
- `evaluation.md`, `model_selection.md`: the reports for this version.

Don't edit files in this folder.
