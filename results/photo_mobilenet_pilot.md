# DropDay MobileNet photo pilot

Used 111 reviewed photos. Rejected manifest rows 0.

A trained logistic classifier uses frozen MobileNetV3 Small image features. The held-out comparison reuses the color-and-edge pilot split and is exploratory. The split keeps each source and physical item together. Phone photos and items outside the six classes still need a separate test.

- Top suggestion correct **18 of 22**.
- Most common class baseline 9 of 22.
- Incorrect pre-fills 0 of 14 pre-filled.
- Validation balanced accuracy 0.79, selected C=10.0.

| Class | Correct | Test photos |
|---|---:|---:|
| laptop | 8 | 9 |
| plastic_bags | 4 | 5 |
| cardboard_paper | 1 | 2 |
| paint | 1 | 1 |
| battery | 3 | 4 |
| spray_can | 1 | 1 |

## Held-out errors

- `images/laptop/commons_196834581.jpg` — laptop predicted as plastic_bags.
- `images/plastic_bags/commons_127820957.jpg` — plastic_bags predicted as spray_can.
- `images/cardboard_paper/commons_103392234.jpg` — cardboard_paper predicted as plastic_bags.
- `images/battery/commons_84934720.jpg` — battery predicted as spray_can.
