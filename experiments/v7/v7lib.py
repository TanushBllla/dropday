"""Shared pieces for the v7 round: candidate pipelines, data loading, and scoring helpers."""

import csv
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, make_pipeline

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import model as ml  # noqa: E402

EXT = ROOT / "data" / "external"
T_TRAIN, T_TEST = EXT / "toronto_v7_train.csv", EXT / "toronto_v7_test.csv"
EMB_NAME = "minishlab/potion-base-8M"


@lru_cache(maxsize=1)
def _static_model():
    from model2vec import StaticModel
    return StaticModel.from_pretrained(EMB_NAME)


@lru_cache(maxsize=None)
def _embed_one(text):
    vec = _static_model().encode([text])[0]
    norm = np.linalg.norm(vec)
    return vec / norm if norm else vec


class Embed(BaseEstimator, TransformerMixin):
    """Sentence vector from static word embeddings (L2-normalized)."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        return np.vstack([_embed_one(str(t)) for t in X])


def candidates_round2():
    """Round 2 list (results/v7_gate.md addendum): Toronto rows weighted by class."""
    out = {"v3": {"features": "tfidf", "C": 10, "ws": 0.0, "wu": 0.0}}
    for C in (10, 30):
        out[f"emb C{C}"] = {"features": "emb", "C": C, "ws": 0.0, "wu": 0.0}
    for feats in ("emb", "hybrid"):
        for C in (10, 30):
            for ws in (0.5, 1.0):
                for wu in (0.05, 0.1):
                    out[f"{feats}+Tb C{C} ws{ws} wu{wu}"] = {"features": feats, "C": C, "ws": ws, "wu": wu}
    return out


def candidates():
    """The frozen round-1 candidate list from results/v7_gate.md."""
    out = {"v3": {"features": "tfidf", "C": 10, "w": 0.0}}
    for w in (0.25, 0.5, 1.0):
        out[f"tfidf+T w{w}"] = {"features": "tfidf", "C": 10, "w": w}
    for C in (3, 10, 30):
        out[f"emb C{C}"] = {"features": "emb", "C": C, "w": 0.0}
        for w in (0.25, 0.5, 1.0):
            out[f"emb+T C{C} w{w}"] = {"features": "emb", "C": C, "w": w}
    for w in (0.25, 0.5, 1.0):
        out[f"hybrid+T w{w}"] = {"features": "hybrid", "C": 10, "w": w}
    return out


def build(cand):
    s = ml.V1
    parts = []
    if cand["features"] in ("tfidf", "hybrid"):
        parts += [("word", TfidfVectorizer(analyzer="word", ngram_range=tuple(s["word_ngrams"]))),
                  ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=tuple(s["char_ngrams"])))]
    if cand["features"] in ("emb", "hybrid"):
        parts.append(("emb", Embed()))
    return make_pipeline(FeatureUnion(parts), LogisticRegression(C=cand["C"], max_iter=5000))


def fit(cand, texts, labels, weights):
    texts, labels, weights = np.asarray(texts), np.asarray(labels), np.asarray(weights, dtype=float)
    keep = weights > 0
    model = build(cand)
    model.fit(texts[keep], labels[keep], logisticregression__sample_weight=weights[keep])
    return model


def load_csv(path):
    rows = list(csv.DictReader(open(path, newline="", encoding="utf-8")))
    return [r["text"] for r in rows], [r["label"] for r in rows]


def training_pool():
    """(texts, labels, source) for data/train.csv + Toronto-train. source: 'dd' or 'tor'."""
    dt, dl = ml.load_examples(ml.TRAIN_CSV)
    tt, tl = load_csv(T_TRAIN)
    return dt + tt, dl + tl, ["dd"] * len(dt) + ["tor"] * len(tt)


def weights_for(cand, source, labels=None):
    """Round 1: one weight w for every Toronto row. Round 2: ws for supported rows, wu for 'not supported'."""
    if "w" in cand:
        return [1.0 if s == "dd" else cand["w"] for s in source]
    return [1.0 if s == "dd" else cand["wu"] if y == "not_supported" else cand["ws"]
            for s, y in zip(source, labels)]


def fit_final(cand):
    texts, labels, source = training_pool()
    return fit(cand, texts, labels, weights_for(cand, source, labels))
