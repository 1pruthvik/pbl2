"""Train a substitute model using only captured API input/output pairs.

``with_proba=False`` learns from hard labels.  ``with_proba=True`` fits a
multi-output Random Forest regressor to the returned probability vectors.  In
both cases ``y`` comes exclusively from the extraction CSV; the Iris training
labels are never passed to this module.
"""

import csv
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor

import config as cfg


def train_surrogate_model(
    X,
    y,
    with_proba=False,
    silent=False,
    out_path=None,
    n_estimators=None,
):
    """Fit and optionally save a surrogate from extracted pairs.

    Parameters
    ----------
    X : array-like, shape (n_samples, 4)
        Synthetic inputs collected by the attacker.
    y : array-like
        Hard labels ``(n_samples,)`` or probability vectors
        ``(n_samples, n_classes)``.
    with_proba : bool
        Select soft-label regression instead of hard-label classification.
    """
    X = np.asarray(X, dtype=float)
    y = np.asarray(y)
    if X.ndim != 2 or X.shape[1] != 4:
        raise ValueError("X must have shape (n_samples, 4)")
    if len(X) == 0:
        raise ValueError("At least one extracted pair is required")

    trees = n_estimators or cfg.N_ESTIMATORS_SURROGATE
    if with_proba:
        y = np.asarray(y, dtype=float)
        if y.ndim != 2 or y.shape[0] != len(X) or y.shape[1] < 2:
            raise ValueError(
                "Probability targets must have shape (n_samples, n_classes) "
                "with at least two classes"
            )
        model = RandomForestRegressor(
            n_estimators=trees,
            random_state=cfg.RANDOM_STATE,
            n_jobs=1,
        )
    else:
        y = np.asarray(y, dtype=int)
        if y.ndim != 1 or len(y) != len(X):
            raise ValueError("Hard-label targets must have shape (n_samples,)")
        model = RandomForestClassifier(
            n_estimators=trees,
            random_state=cfg.RANDOM_STATE,
            n_jobs=1,
        )

    if not silent:
        output = "probability vectors" if with_proba else "hard labels"
        print(f"[surrogate] Training on {len(X)} captured pairs using {output} ...")
    model.fit(X, y)
    if not silent:
        print("[surrogate] Training complete.")
    if out_path is not None:
        joblib.dump(model, out_path)
    return model


def surrogate_probabilities(model, X, with_proba=False):
    """Return a probability-like matrix for uncertainty-based query selection."""
    X = np.asarray(X, dtype=float)
    if with_proba:
        values = np.asarray(model.predict(X), dtype=float)
        values = np.clip(values, 0.0, 1.0)
        totals = values.sum(axis=1, keepdims=True)
        # A regressor can produce an all-zero row on unusual inputs.  A uniform
        # row is a safe, neutral fallback for ranking uncertainty.
        values = np.divide(
            values,
            totals,
            out=np.full_like(values, 1.0 / values.shape[1]),
            where=totals > 0,
        )
        return values
    return np.asarray(model.predict_proba(X), dtype=float)


def surrogate_predict(model, X, with_proba=False):
    """Convert either surrogate type into integer class predictions."""
    if with_proba:
        return np.argmax(np.asarray(model.predict(X)), axis=1).astype(int)
    return np.asarray(model.predict(X), dtype=int)


def load_pairs(csv_path, with_proba):
    """Load only the fields needed for surrogate training from an API capture."""
    X, y = [], []
    with open(csv_path, newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            X.append([float(row[name]) for name in cfg.FEATURE_NAMES])
            if with_proba:
                y.append([float(row[f"p_{name}"]) for name in cfg.CLASS_NAMES])
            else:
                y.append(int(row["label"]))
    if not X:
        raise ValueError(f"No captured pairs found in {csv_path}")
    return np.asarray(X, dtype=float), np.asarray(y, dtype=float if with_proba else int)


# Backwards-compatible private alias for small scripts/notebooks.
_load_pairs = load_pairs


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "label"
    if mode not in {"label", "proba"}:
        raise SystemExit("usage: python src/train_surrogate.py [label|proba]")
    with_proba = mode == "proba"
    csv_path = cfg.CAPTURED_PROBA_CSV if with_proba else cfg.CAPTURED_LABEL_CSV
    out_path = cfg.SURROGATE_PROBA_PATH if with_proba else cfg.SURROGATE_LABEL_PATH
    X, y = load_pairs(csv_path, with_proba)
    train_surrogate_model(X, y, with_proba=with_proba, out_path=out_path)
    print(f"Surrogate saved -> {out_path}")
