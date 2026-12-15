# DropDay photo candidate v2 (MobileNetV3 Small features + logistic regression)

Trained 9126 photos in 7 classes (rejected manifest rows: 0). Split by item: train 5476, validation 1825, test 1825. C=30.0 picked on validation balanced accuracy (0.913).

**Read this first:** the held-out test photos come from the same datasets as the training photos (web product shots, stock photos, Kaggle and Roboflow sets), so this score is optimistic. It is not the phone-photo test. Suggestions stay off until a model passes [phone_batch_gate.md](phone_batch_gate.md).

- Top choice right: **1692 of 1825** (92.7%); balanced accuracy 0.904.
- Pre-filled 1631 of 1825; wrong pre-fills **64**.

| Class | Photos | Test | Right | Pre-filled | Wrong pre-fills |
|---|---:|---:|---:|---:|---:|
| laptop | 812 | 162 | 153 | 155 | 4 |
| plastic_bags | 738 | 147 | 131 | 136 | 9 |
| cardboard_paper | 1910 | 369 | 343 | 341 | 18 |
| paint | 205 | 47 | 40 | 41 | 2 |
| battery | 1539 | 317 | 288 | 287 | 10 |
| spray_can | 447 | 93 | 79 | 6 | 6 |
| textiles | 3475 | 690 | 658 | 665 | 15 |

**Most common mix-ups (true → guessed):** laptop → cardboard_paper (5); laptop → battery (3); cardboard_paper → battery (8); cardboard_paper → plastic_bags (6); paint → spray_can (3); paint → battery (2); spray_can → paint (5); spray_can → battery (5); battery → spray_can (14); battery → cardboard_paper (11); plastic_bags → cardboard_paper (7); plastic_bags → textiles (6); textiles → plastic_bags (12); textiles → cardboard_paper (10)

## Right by source (test photos)

| Source | Right | Test |
|---|---:|---:|
| ds_kaggle_custom_waste | 222 | 249 |
| ds_wd_clothes | 196 | 209 |
| datasets | 181 | 205 |
| ds_kaggle12_clothes | 199 | 202 |
| ds_wd_shoes | 126 | 133 |
| openverse | 110 | 117 |
| ds_trashnet | 101 | 109 |
| commons | 77 | 92 |
| ds_kaggle12 | 75 | 78 |
| ds_kaggle12_shoes | 69 | 70 |
| ds_wd_battery | 63 | 68 |
| ds_trashbox_bags | 51 | 55 |
| ds_wd_paper | 41 | 43 |
| ds_wd_cardboard | 36 | 36 |
| ds_rf_spray | 22 | 22 |
| ds_trashbox_laptops | 19 | 21 |
| ds_rf_wdd1_paint | 13 | 15 |
| ds_rf_wd16_aerosol | 13 | 14 |
| ds_rf_spray_can_v3 | 12 | 13 |
| ds_trashbox_spray | 10 | 13 |
| ds_rf_wdd1_bags | 10 | 11 |
| ds_kaggle_custom_waste_plastic | 9 | 10 |
| ds_rf_plastic_multiclass_bags | 8 | 10 |
| ds_hf_waste_plastic | 8 | 8 |
| ds_rf_wd16_paint | 7 | 7 |
| ds_hf_giz_ewaste | 5 | 5 |
| ds_rf_paintcans2_latex | 3 | 3 |
| ds_trashbox_paint | 3 | 3 |
| ds_kaggle_custom_waste_ewaste_laptops | 1 | 2 |
| ds_kaggle12_plastic | 2 | 2 |

## Photo licenses in the training data

| Permission | Photos |
|---|---:|
| kaggle_web | 5113 |
| cc_by | 2042 |
| cc_by_nc_sa | 1287 |
| cc_by_sa | 493 |
| cc0 | 152 |
| public_domain | 39 |

`kaggle_web` = photos collected from the web by the Kaggle, Hugging Face or Roboflow uploaders (original photographers unknown; copyright stays with them), used by the owner's choice for this non-commercial project. `cc_by_nc_sa` = the Kaggle Custom Waste set. Images and the model stay on this computer (gitignored).
