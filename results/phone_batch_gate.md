# Phone-photo test: rules written before any phone photo exists (2026-11-09)

Photo suggestions stay **off** (manual selection) until a model passes this test. The rules below are
fixed now, before batch 01 arrives, so they can't be bent to fit the results.

## What gets scored

Two frozen pilot models, unchanged since Codex's handoff (SHA-256):

| Model | File | SHA-256 |
|---|---|---|
| Color/edge pilot | `models/photo_model_commons_pilot.joblib` | `8b0cc97ba79fdeed8f5eac5d677158f7342f771d526a160b3828a5beff4ba526` |
| MobileNetV3 Small pilot | `models/photo_model_mobilenet_pilot.joblib` | `58a202c70eb848cf2779dab442f3360f260b9280e01a220b85c4b63dc6641694` |

Both were trained only on 111 Wikimedia Commons photos. The pre-fill rule stays as it is: score ≥ 0.6 and
0.25 ahead of the next guess, and a spray can is never pre-filled.

**Batch 01:**
- two people, each with their own items;
- for each of the six classes, one item photographed from three angles (36 photos, 12 items);
- a few out-of-scope items.

How to collect it: [volunteer/phone-photo-request.md](../volunteer/phone-photo-request.md).

## Order of steps

1. **Labels first.** One label per item, decided from the item itself.
   - Only genuinely unclear labels are asked about.
   - An item still unclear before scoring is left out, and the report lists it.
2. **Lock.** `experiments/photo/score_phone_batch.py lock` fingerprints the manifest and every photo. It refuses if:
   - any label is still `unsure`;
   - any photo matches a training photo or a volunteer reference photo.
3. **Score once.** `... score` checks the lock and scores both models, then writes `results/phone_batch_01.md`.
   - It won't score a second time.
   - No setting changes after scoring.

## Pass rules (all must hold)

| | Rule |
|---|---|
| P1 | **No wrong pre-fills** on in-scope photos |
| P2 | **No out-of-scope photo is pre-filled** as one of the six classes |
| P3 | The top choice is right on at least **75%** of in-scope photos (27 of 36) |
| P4 | It pre-fills at least **one third** of in-scope photos (12 of 36); otherwise it saves nobody a tap |
| P5 | **No broken class:** each class gets the top choice right on at least half its photos |

A spray-can photo counts as right when the top guess is `spray_can`. The app then asks what's in the
can and whether it's empty.

## After scoring

- **If no model passes:**
  - Photo suggestions stay off.
  - Batch 01 may then be used for training in a later round, but a new batch 02 is needed to test that round.
- **If a model passes**, turning suggestions on still needs your go-ahead.
  - It's done by writing `models/photo_enabled.json` with that model's fingerprint.
  - The MobileNet model would also need PyTorch in the app's install. *(Update, same day: PyTorch is
    now in the project's `.venv` as an optional extra, `requirements-photo.txt`, so batch 01 can be
    scored. Moving it into the app's own requirements is still a separate decision.)*
- **Either way:**
  - Paint type, battery type, and what's in a spray can (and whether it's empty) stay questions for the person.
  - The text path and the town rules don't change.

**Limits of this test.** Two people and twelve items is a small check of new cameras and rooms, not
proof that it works for everyone. The report will say so.
