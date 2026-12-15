# DropDay photo candidate v2 (MobileNetV3 Small features + logistic regression)

Trained 9168 photos in 7 classes (rejected manifest rows: 0). Split by item: train 5501, validation 1834, test 1833. C=30.0 picked on validation balanced accuracy (0.908).

**Read this first:** the held-out test photos come from the same datasets as the training photos (web product shots, stock photos, Kaggle and Roboflow sets), so this score is optimistic. It is not the phone-photo test. Suggestions stay off until a model passes [phone_batch_gate.md](phone_batch_gate.md).

- Top choice right: **1694 of 1833** (92.4%); balanced accuracy 0.890.
- Pre-filled 1640 of 1833; wrong pre-fills **71**.

| Class | Photos | Test | Right | Pre-filled | Wrong pre-fills |
|---|---:|---:|---:|---:|---:|
| laptop | 812 | 169 | 156 | 162 | 7 |
| plastic_bags | 738 | 132 | 118 | 122 | 9 |
| cardboard_paper | 1910 | 387 | 359 | 359 | 16 |
| paint | 205 | 41 | 32 | 36 | 4 |
| battery | 1539 | 332 | 299 | 296 | 10 |
| spray_can | 489 | 89 | 75 | 8 | 8 |
| textiles | 3475 | 683 | 655 | 657 | 17 |

**Most common mix-ups (true → guessed):** laptop → cardboard_paper (9); laptop → battery (3); cardboard_paper → plastic_bags (8); cardboard_paper → battery (7); paint → spray_can (5); paint → battery (3); battery → spray_can (13); battery → cardboard_paper (12); plastic_bags → cardboard_paper (6); plastic_bags → textiles (5); spray_can → battery (7); spray_can → paint (4); textiles → plastic_bags (15); textiles → cardboard_paper (7)

## Right by source (test photos)

| Source | Right | Test |
|---|---:|---:|
| ds_kaggle_custom_waste | 225 | 260 |
| datasets | 191 | 218 |
| ds_wd_clothes | 185 | 193 |
| ds_kaggle12_clothes | 188 | 192 |
| ds_wd_shoes | 140 | 144 |
| openverse | 113 | 117 |
| ds_trashnet | 103 | 109 |
| commons | 68 | 81 |
| ds_kaggle12 | 79 | 81 |
| ds_wd_battery | 71 | 75 |
| ds_kaggle12_shoes | 70 | 73 |
| ds_wd_paper | 51 | 52 |
| ds_trashbox_bags | 43 | 48 |
| ds_wd_cardboard | 32 | 32 |
| ds_trashbox_laptops | 20 | 25 |
| ds_rf_spray | 20 | 21 |
| ds_rf_wdd1_paint | 10 | 15 |
| ds_rf_wd16_aerosol | 14 | 15 |
| ds_rf_plastic_multiclass_bags | 9 | 11 |
| ds_kaggle_custom_waste_plastic | 10 | 10 |
| ds_rf_wdd1_bags | 9 | 10 |
| ds_rf_spray_can_v3 | 8 | 10 |
| ds_hf_waste_plastic | 9 | 9 |
| ds_rf_wd16_paint | 7 | 8 |
| ds_trashbox_spray | 6 | 8 |
| ds_hf_giz_ewaste | 4 | 6 |
| ds_kaggle12_plastic | 3 | 4 |
| ds_rf_paintcans2_latex | 3 | 3 |
| ds_kaggle_custom_waste_ewaste_laptops | 2 | 2 |
| ds_trashbox_paint | 1 | 1 |

## Photo licenses in the training data

| Permission | Photos |
|---|---:|
| kaggle_web | 5113 |
| cc_by | 2054 |
| cc_by_nc_sa | 1287 |
| cc_by_sa | 515 |
| cc0 | 155 |
| public_domain | 44 |

`kaggle_web` = photos collected from the web by the Kaggle, Hugging Face or Roboflow uploaders (original photographers unknown; copyright stays with them), used by the owner's choice for this non-commercial project. `cc_by_nc_sa` = the Kaggle Custom Waste set. Images and the model stay on this computer (gitignored).
