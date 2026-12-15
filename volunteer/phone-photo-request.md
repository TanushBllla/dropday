# Phone-photo request (batch 01)

**What this is for.** A test of OneTrip's photo suggestions on real phone photos, run before
suggestions are turned on. These photos are **not** used for training until after the test.

**Who.**
- Two people (**A** and **B**), each photographing **their own, different** items.
- Use letters, never names.
- If someone is under 18, follow your school's rules for permission.

## Message to send (copy, then fill in A or B)

> Hi! I'm testing a school project that suggests where household items should be dropped off.
> Could you take **24 photos** with your phone? There are 7 items with 3 photos each, plus 3 other
> things with 1 photo each. The list is below.
>
> - One item per photo, filling most of the picture.
> - For the 3 photos of an item, change the angle (front, side, top) or the spot it's sitting in.
> - Please keep out faces, mail, addresses, name labels and anything personal. Laptop screen off.
> - Name or number them in order (1 to 24), or send them in order and tell me the numbers.
>
> I'll keep the photos on my computer, only use them to test and improve the project, and delete
> them if you ask. Is that OK?

## Shot list for person A (person B is the same, with `B` instead of `A`)

| Photo | Item ID | Take a photo of | Angle |
|---|---|---|---|
| A01–A03 | `A-laptop` | a laptop or Chromebook (any condition) | 3 different angles |
| A04–A06 | `A-plasticbag` | a plastic grocery bag | 3 (flat, crumpled, held) |
| A07–A09 | `A-paper` | a paper bag **or** a cardboard box | 3 different angles |
| A10–A12 | `A-paint` | a paint can (any kind; we ask the type separately) | 3 (show the label in one) |
| A13–A15 | `A-battery` | a battery (any kind; we ask the type separately) | 3 different angles |
| A16–A18 | `A-aerosol` | an aerosol / spray can (full or empty; we ask separately) | 3 different angles |
| A19–A21 | `A-textiles` | a piece of clothing or a pair of shoes | 3 (folded, spread out, held) |
| A22 | `A-other1` | a houseplant or a piece of fruit | 1 |
| A23 | `A-other2` | a mug or cup | 1 |
| A24 | `A-other3` | a plastic water bottle | 1 |

**Why these other items:**
- A22–A24 are **out of scope**: OneTrip's photo model doesn't cover them. The test checks that it
  asks instead of confidently picking one of the seven.
- A water bottle is a deliberate look-alike for plastic bags.

## When the photos arrive

1. **Put each person's originals in their own folder**, for example
   `photos/phone_batch_01/raw/A/`. iPhone HEIC files are fine.
2. **Convert and clean them:**

   ```bash
   python experiments/photo/score_phone_batch.py prepare photos/phone_batch_01/raw/A A
   ```

   This saves a JPG copy of each photo in `photos/phone_batch_01/images/`. It:
   - applies the phone's rotation;
   - **removes location and camera data**;
   - names each file by its photo number (A01.jpg, A02.jpg …), in the order the files sort by name.

   Check that the numbers match the shot list before going on.
3. **Fill in the manifest.** Copy `photos/phone_batch_template.csv` to
   `photos/phone_batch_01/manifest.csv`, then fill in `label` from what's actually in each photo:
   - one of `laptop`, `plastic_bags`, `cardboard_paper`, `paint`, `battery`, `spray_can`, `textiles`, `out_of_scope`;
   - or `unsure` if you can't tell, then ask about just those.

   The `requested` column is only what was asked for. If someone photographed a different item,
   label what's really there.
4. **Lock, then score once:** run `... lock`, then `... score`. The pass rules are in
   [results/phone_batch_gate.md](../results/phone_batch_gate.md), fixed before any photo arrived.

`photos/phone_batch_01/` stays on your computer and isn't uploaded to GitHub.
