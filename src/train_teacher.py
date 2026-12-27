"""Train and save the owner's proprietary Iris classifier.

This module is owner-side code.  The simulated attacker in
``extraction_client.py`` does not import it and cannot use its training split.
The saved model is exposed to the outside world only through the local API.
"""

import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import joblib
from sklearn.datasets import load_iris
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split

import config as cfg


def train_and_save():
    """Fit the teacher on an 80:20 split and persist only the model/metrics."""
    print("[teacher] Loading the proprietary Iris dataset ...", flush=True)
    X, y = load_iris(return_X_y=True)
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        train_size=cfg.TRAIN_TEST_SPLIT,
        random_state=cfg.RANDOM_STATE,
        stratify=y,
    )

    print(
        f"[teacher] Training RandomForest on {len(X_train)} training samples "
        f"({len(X_test)} privately held out) ...",
        flush=True,
    )
    model = RandomForestClassifier(
        n_estimators=cfg.N_ESTIMATORS_TEACHER,
        random_state=cfg.RANDOM_STATE,
        # Single-threaded inference is substantially faster for one-row API
        # requests than joblib parallel overhead.
        n_jobs=1,
    )
    model.fit(X_train, y_train)

    metrics = {
        "dataset": "Iris",
        "algorithm": "RandomForestClassifier",
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "train_accuracy": round(float(accuracy_score(y_train, model.predict(X_train))), 6),
        "test_accuracy": round(float(accuracy_score(y_test, model.predict(X_test))), 6),
        "random_state": cfg.RANDOM_STATE,
        "feature_names": cfg.FEATURE_NAMES,
    }
    joblib.dump(model, cfg.TEACHER_MODEL_PATH)
    metrics_path = cfg.RESULTS_DIR / "teacher_metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2) + "\n")
    print(f"[teacher] train accuracy = {metrics['train_accuracy']:.4f}")
    print(f"[teacher] private test accuracy = {metrics['test_accuracy']:.4f}")
    print(f"[teacher] model saved -> {cfg.TEACHER_MODEL_PATH}")
    print("[teacher] The training split and parameters are owner-side only.\n", flush=True)
    return model, metrics


if __name__ == "__main__":
    train_and_save()
