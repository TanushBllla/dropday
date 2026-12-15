"""DropDay photo suggestions: a small local image classifier that only *suggests* an item category.

The person always confirms or corrects it, and answers what a photo can't show (paint type, battery
type, whether a spray can is empty). Official town rules still decide the trip. Photos are read in
memory; nothing here saves them.

Features are plain numpy (color histogram + edge-direction histogram), so this needs no new
dependency or download. A pretrained network (transfer learning) would likely do much better; see
PHOTO-DATA.md. Train with `python train_photos.py`.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).parent
MODEL_PATH = ROOT / "models" / "photo_model.joblib"
FEATURE_VERSION = "color-edge-v1"
MOBILENET_VERSION = "mobilenet-v3-small-imagenet1k-v1-l2"  # candidate v2 (experiments/photo/run_mobilenet_v2.py)

# Photo classes -> what the app suggests. A spray can is never pre-filled: the photo can't show
# what's inside or whether it's empty, so the person picks it and the rules ask those questions.
PHOTO_CLASSES = {
    "laptop": "laptop",
    "plastic_bags": "plastic_bags",
    "cardboard_paper": "cardboard_paper",
    "paint": "paint",
    "battery": "battery",
    "spray_can": None,
    "textiles": "textiles",  # clothes and shoes (added 2026-12-14)
}
SPRAY_CHOICES = ["aerosol_can", "not_supported"]
MIN_SCORE, MIN_MARGIN = 0.6, 0.25  # pre-fill only when clearly ahead; otherwise one-tap choices
SIZE = 128


def load_image(path):
    """Open a photo, apply the phone's rotation tag, and return RGB pixels (EXIF and the rest dropped)."""
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im)
        return im.convert("RGB").copy()


def features(img):
    """A fixed-length vector: HSV color histogram + edge-direction histogram on a 4x4 grid."""
    img = ImageOps.fit(img.convert("RGB"), (SIZE, SIZE))
    hsv = np.asarray(img.convert("HSV"), dtype=np.float32) / 255.0
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    color, _ = np.histogramdd(np.stack([h.ravel(), s.ravel(), v.ravel()], 1), bins=(8, 4, 4),
                              range=((0, 1), (0, 1), (0, 1)))
    color = color.ravel() / color.sum()
    gray = np.asarray(img.convert("L"), dtype=np.float32) / 255.0
    gy, gx = np.gradient(gray)
    mag, ang = np.hypot(gx, gy), (np.arctan2(gy, gx) % np.pi)
    cells = []
    step = SIZE // 4
    for r in range(4):
        for c in range(4):
            m = mag[r * step:(r + 1) * step, c * step:(c + 1) * step].ravel()
            a = ang[r * step:(r + 1) * step, c * step:(c + 1) * step].ravel()
            hist, _ = np.histogram(a, bins=8, range=(0, np.pi), weights=m)
            cells.append(hist / (hist.sum() + 1e-6))
    stats = [v.mean(), v.std(), s.mean(), s.std(), mag.mean(), (mag > 0.1).mean()]
    return np.concatenate([color, np.concatenate(cells), stats]).astype(np.float32)


def load_model(path=MODEL_PATH):
    """The trained bundle, or None when no photo model has been trained yet."""
    path = Path(path)
    if not path.exists():
        return None
    import joblib
    bundle = joblib.load(path)
    return bundle if bundle.get("feature_version") in (FEATURE_VERSION, MOBILENET_VERSION) else None


_ENCODER = None


def mobilenet_features(img):
    """Frozen MobileNetV3 Small (ImageNet) features, L2-normalized, exactly as candidate v2 was trained.
    Needs PyTorch + torchvision; the weights (about 10 MB) download once, then it works offline."""
    global _ENCODER
    import torch
    from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small
    if _ENCODER is None:
        weights = MobileNet_V3_Small_Weights.IMAGENET1K_V1
        _ENCODER = (weights.transforms(), mobilenet_v3_small(weights=weights).eval())
    transform, encoder = _ENCODER
    with torch.inference_mode():
        x = encoder.avgpool(encoder.features(transform(img.convert("RGB"))[None])).flatten(1).numpy()[0]
    return x / (np.linalg.norm(x) or 1.0)


def vectorize(bundle, img):
    """The feature vector the bundle's model was trained on."""
    return mobilenet_features(img) if bundle.get("feature_version") == MOBILENET_VERSION else features(img)


ENABLED_PATH = ROOT / "models" / "photo_enabled.json"


def load_enabled_model(enabled_path=ENABLED_PATH):
    """The model the app may use for suggestions, or None (manual photo selection).

    Training never turns suggestions on. A model is used only when photo_enabled.json names it and its
    file fingerprint still matches: that record is written by hand after a model passes the separate
    phone-photo test (results/phone_batch_gate.md), with the owner's go-ahead.
    """
    import hashlib
    import json
    enabled_path = Path(enabled_path)
    if not enabled_path.exists():
        return None
    record = json.loads(enabled_path.read_text(encoding="utf-8"))
    path = enabled_path.parent / record["model_file"]
    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
        return None
    return load_model(path)


def suggest(bundle, img):
    """Ranked photo classes and what the app should do with them. Never final: the person confirms."""
    if bundle is None:
        return {"status": "no_model", "ranked": [], "preselect": None, "choices": []}
    probs = bundle["model"].predict_proba(vectorize(bundle, img)[None, :])[0]
    ranked = sorted(zip(bundle["model"].classes_, probs), key=lambda p: -p[1])
    (top, p1), (second, p2) = ranked[0], ranked[1]
    if top == "spray_can":
        return {"status": "spray_can", "ranked": ranked, "preselect": None, "choices": SPRAY_CHOICES}
    choices = [PHOTO_CLASSES[c] for c, _ in ranked[:2] if PHOTO_CLASSES[c]]
    sure = p1 >= MIN_SCORE and p1 - p2 >= MIN_MARGIN
    return {"status": "sure" if sure else "unsure", "ranked": ranked,
            "preselect": PHOTO_CLASSES[top] if sure else None, "choices": [] if sure else choices}
