"""Merge reviewed gathered photos into photos/images and photos/manifest.csv. Run from the DropDay folder.

    python experiments/photo/merge_gathered.py GATHER_DIR REJECTS_JSON

GATHER_DIR holds <class>/<source>/images/*.jpg plus rows.jsonl (one JSON object per kept photo, with label,
source_id, author, license, license_name, license_url, page_url). REJECTS_JSON maps a source folder (its path,
or "<class>/<source>") to the files an independent reviewer rejected, plus optional "reviewed" (the only
folders to merge), "cap" ({"<class>/<source>": n}, a fixed random sample for low-diversity sets) and
"license_override":
{"<class>/<source>": "kaggle_web"} for sets whose stated license turned out not to cover the photos.

- The existing manifest rows (the 111 Commons photos) are kept as they are.
- A final near-duplicate pass (8x8 difference hash, distance <= 4) runs across every class and source, so
  a photo that came in from two datasets is kept once. A photo with two different labels is dropped.
- Each gathered photo is its own item (item_id = its source id); `source` is the dataset or photographer.
"""
import csv
import json
import random
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import train_photos  # noqa: E402

PHOTOS = ROOT / "photos"
LICENSES = {"cc0", "public_domain", "cc_by", "cc_by_sa", "cc_by_nc_sa", "kaggle_web"}
OPEN_SOURCES = {"openverse", "commons", "datasets"}  # per-photo authors; other folders are one dataset each


def dhash(path):
    im = Image.open(path).convert("L").resize((9, 8))
    a = np.asarray(im, dtype=np.int16)
    return np.packbits((a[:, 1:] > a[:, :-1]).flatten())


def near(h, seen):
    if not seen:
        return None
    bits = np.unpackbits(np.bitwise_xor(np.stack([s[0] for s in seen]), h), axis=1).sum(axis=1)
    i = int(np.argmin(bits))
    return seen[i] if bits[i] <= 4 else None


def main(gather, rejects_file):
    gather = Path(gather)
    spec = json.loads(Path(rejects_file).read_text())
    override = spec.pop("license_override", {})
    reviewed = set(spec.pop("reviewed", []))
    cap = spec.pop("cap", {})  # {"<class>/<source>": n}: keep a fixed random sample (low-diversity sets)
    rejected = {}
    for key, files in spec.items():
        rel = str(Path(key).resolve().relative_to(gather.resolve())) if key.startswith("/") else key
        rejected.setdefault(rel.strip("/"), set()).update(Path(f).name for f in files)

    with open(PHOTOS / "manifest.csv", newline="", encoding="utf-8") as f:
        old = [r for r in csv.DictReader(f) if not r["file"].startswith("images/gathered/")]
    seen = [(dhash(PHOTOS / r["file"]), r["label"], r["file"]) for r in old if (PHOTOS / r["file"]).is_file()]

    out_dir = PHOTOS / "images" / "gathered"
    if out_dir.exists():
        shutil.rmtree(out_dir)
    new, stats = [], {}
    for rows_file in sorted(gather.glob("*/*/rows.jsonl")):
        folder = rows_file.parent
        rel = f"{folder.parent.name}/{folder.name}"
        if reviewed and rel not in reviewed:
            continue
        bad = rejected.get(rel, set())
        st = stats.setdefault(rel, {"rows": 0, "reviewer": 0, "dupe": 0, "conflict": 0, "license": 0, "kept": 0})
        lines = [ln for ln in rows_file.read_text().splitlines() if ln.strip()]
        if rel in cap and len(lines) > cap[rel]:
            st["capped"] = len(lines) - cap[rel]
            lines = sorted(random.Random(2026).sample(lines, cap[rel]))
        for line in lines:
            r = json.loads(line)
            st["rows"] += 1
            src = folder / r["file"]
            if not src.is_file():  # some rows give the bare file name
                src = folder / "images" / Path(r["file"]).name
            if src.name in bad:
                st["reviewer"] += 1
                continue
            lic = override.get(rel, r.get("license"))
            if not src.is_file():
                st["missing"] = st.get("missing", 0) + 1
                continue
            if lic not in LICENSES:
                st["license"] += 1
                continue
            h = dhash(src)
            hit = near(h, seen)
            if hit:
                st["conflict" if hit[1] != r["label"] else "dupe"] += 1
                continue
            dest = out_dir / r["label"] / folder.name / src.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            file = str(dest.relative_to(PHOTOS))
            seen.append((h, r["label"], file))
            source = (f"{folder.name}:{r.get('author') or 'unknown'}" if folder.name in OPEN_SOURCES
                      else folder.name)
            note = ", ".join(x for x in (r.get("license_name"), r.get("author")) if x)
            note += ". " + " ".join(x for x in (r.get("page_url"), r.get("license_url")) if x)
            new.append({"file": file, "label": r["label"], "item_id": f"{folder.name}:{r['source_id']}",
                        "source": source, "permission": lic, "permission_note": note.strip(),
                        "camera": "", "lighting": "", "background": "",
                        "notes": "cropped to the item" if r.get("cropped") else ""})
            st["kept"] += 1

    with open(PHOTOS / "manifest.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=train_photos.COLUMNS)
        w.writeheader()
        w.writerows({k: r.get(k, "") for k in train_photos.COLUMNS} for r in old + new)
    print(f"{'folder':44} rows reviewer dupe conflict license kept")
    for rel, st in stats.items():
        print(f"{rel:44} {st['rows']:4} {st['reviewer']:8} {st['dupe']:4} {st['conflict']:8} {st['license']:7} {st['kept']:4}")
    by = {}
    for r in old + new:
        by[r["label"]] = by.get(r["label"], 0) + 1
    print("\nmanifest:", len(old) + len(new), "photos;", by)


if __name__ == "__main__":
    main(*sys.argv[1:3])
