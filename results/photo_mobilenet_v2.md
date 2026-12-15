# DropDay photo candidate v2 (MobileNetV3 Small features + logistic regression)

Trained 8757 photos in 7 classes (rejected manifest rows: 0). Split by item: train 5254, validation 1752, test 1751. C=10.0 picked on validation balanced accuracy (0.932).

**Read this first:** the held-out test photos come from the same datasets as the training photos (web product shots, stock photos, Kaggle and Roboflow sets), so this score is optimistic. It is not the phone-photo test. Suggestions stay off until a model passes [phone_batch_gate.md](phone_batch_gate.md).

- Top choice right: **1637 of 1751** (93.5%); balanced accuracy 0.913.
- Pre-filled 1563 of 1751; wrong pre-fills **47**.

| Class | Photos | Test | Right | Pre-filled | Wrong pre-fills |
|---|---:|---:|---:|---:|---:|
| laptop | 812 | 178 | 169 | 170 | 5 |
| plastic_bags | 672 | 128 | 121 | 118 | 2 |
| cardboard_paper | 1910 | 355 | 327 | 317 | 13 |
| paint | 78 | 18 | 14 | 15 | 2 |
| battery | 1539 | 334 | 309 | 297 | 6 |
| spray_can | 271 | 52 | 48 | 2 | 2 |
| textiles | 3475 | 686 | 649 | 644 | 17 |

**Most common mix-ups (true → guessed):** laptop → cardboard_paper (6); laptop → battery (1); cardboard_paper → battery (9); cardboard_paper → plastic_bags (8); paint → plastic_bags (2); paint → battery (1); battery → spray_can (14); battery → cardboard_paper (6); plastic_bags → cardboard_paper (2); plastic_bags → spray_can (2); spray_can → battery (4); textiles → plastic_bags (15); textiles → cardboard_paper (14)

## Right by source (test photos)

| Source | Right | Test |
|---|---:|---:|
| ds_kaggle_custom_waste | 241 | 264 |
| datasets | 183 | 199 |
| ds_kaggle12_clothes | 186 | 192 |
| ds_wd_clothes | 186 | 192 |
| ds_wd_shoes | 135 | 141 |
| openverse | 114 | 121 |
| ds_trashnet | 85 | 92 |
| commons | 77 | 87 |
| ds_kaggle12 | 75 | 81 |
| ds_kaggle12_shoes | 73 | 80 |
| ds_wd_battery | 73 | 78 |
| ds_trashbox_bags | 46 | 50 |
| ds_wd_paper | 41 | 42 |
| ds_wd_cardboard | 21 | 22 |
| ds_rf_spray | 20 | 20 |
| ds_trashbox_laptops | 14 | 16 |
| ds_kaggle_custom_waste_plastic | 14 | 14 |
| ds_rf_spray_can_v3 | 12 | 14 |
| ds_trashbox_spray | 11 | 13 |
| ds_rf_plastic_multiclass_bags | 10 | 11 |
| ds_hf_waste_plastic | 10 | 10 |
| ds_hf_giz_ewaste | 5 | 7 |
| ds_trashbox_paint | 2 | 2 |
| ds_kaggle12_plastic | 2 | 2 |
| ds_kaggle_custom_waste_ewaste_laptops | 1 | 1 |

## Photo licenses in the training data

| Permission | Photos |
|---|---:|
| kaggle_web | 4924 |
| cc_by | 1926 |
| cc_by_nc_sa | 1287 |
| cc_by_sa | 444 |
| cc0 | 145 |
| public_domain | 31 |

`kaggle_web` = photos collected from the web by the Kaggle, Hugging Face or Roboflow uploaders (original photographers unknown; copyright stays with them), used by the owner's choice for this non-commercial project. `cc_by_nc_sa` = the Kaggle Custom Waste set. Images and the model stay on this computer (gitignored).
