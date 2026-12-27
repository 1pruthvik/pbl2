"""Owner-side comparison of the teacher and extracted surrogate models.

The attacker never performs this evaluation.  The owner uses the private Iris
test labels for accuracy and a separate synthetic input sample for fidelity:

    prediction agreement = fraction of inputs where teacher(x) == surrogate(x)

High agreement indicates functional extraction.  It does not mean that the
surrogate has the teacher's architecture, parameters, or training data.
"""

import csv
import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import joblib
import numpy as np
from sklearn.datasets import load_iris
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split

import config as cfg
from src.train_surrogate import surrogate_predict


def _split_iris():
    X, y = load_iris(return_X_y=True)
    return train_test_split(
        X,
        y,
        train_size=cfg.TRAIN_TEST_SPLIT,
        random_state=cfg.RANDOM_STATE,
        stratify=y,
    )


def _evaluation_data():
    """Return private Iris test data plus independent uniform query inputs."""
    _, X_test, _, y_test = _split_iris()
    rng = np.random.default_rng(7)
    lo = np.asarray([r[0] for r in cfg.FEATURE_RANGES], dtype=float)
    hi = np.asarray([r[1] for r in cfg.FEATURE_RANGES], dtype=float)
    X_random = rng.uniform(lo, hi, size=(cfg.EVALUATION_RANDOM_SAMPLES, 4))
    X_all = np.vstack([X_test, X_random])
    return X_test, y_test, X_random, X_all


def _captured_pair_count(path):
    try:
        with open(path, newline="") as handle:
            return max(0, sum(1 for _ in csv.reader(handle)) - 1)
    except FileNotFoundError:
        return 0


def _save_plot(results):
    """Save a small agreement chart when matplotlib is available."""
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return
    names = list(results["experiments"])
    if not names:
        return
    values = [results["experiments"][name]["prediction_agreement"] for name in names]
    fig, axis = plt.subplots(figsize=(7, 4))
    bars = axis.bar(names, values, color=["#4c78a8", "#f58518"][: len(names)])
    axis.axhline(
        cfg.EXTRACTION_SUCCESS_THRESHOLD,
        color="red",
        linestyle="--",
        label="extraction threshold",
    )
    axis.set_ylim(0, 1.05)
    axis.set_ylabel("Prediction agreement / fidelity")
    axis.set_title("Teacher vs. surrogate models")
    axis.legend()
    for bar, value in zip(bars, values):
        axis.text(bar.get_x() + bar.get_width() / 2, value + 0.02, f"{value:.3f}", ha="center")
    fig.tight_layout()
    fig.savefig(cfg.RESULTS_DIR / "agreement.png", dpi=150)
    plt.close(fig)


def evaluate():
    teacher = joblib.load(cfg.TEACHER_MODEL_PATH)
    X_test, y_test, X_random, X_all = _evaluation_data()
    teacher_test = teacher.predict(X_test)
    teacher_all = teacher.predict(X_all)
    teacher_test_accuracy = float(accuracy_score(y_test, teacher_test))

    results = {
        "metric_definition": "fraction of evaluation inputs with identical teacher/surrogate class predictions",
        "teacher_test_accuracy": round(teacher_test_accuracy, 6),
        "evaluation": {
            "private_iris_test_samples": int(len(X_test)),
            "independent_random_samples": int(len(X_random)),
            "extraction_success_threshold": cfg.EXTRACTION_SUCCESS_THRESHOLD,
        },
        "experiments": {},
    }

    experiments = [
        ("label-only", cfg.SURROGATE_LABEL_PATH, False, cfg.CAPTURED_LABEL_CSV),
        ("with-probabilities", cfg.SURROGATE_PROBA_PATH, True, cfg.CAPTURED_PROBA_CSV),
    ]
    for name, model_path, with_proba, capture_path in experiments:
        try:
            surrogate = joblib.load(model_path)
        except FileNotFoundError:
            print(f"[compare] Skipping '{name}': {model_path} does not exist")
            continue
        surrogate_test = surrogate_predict(surrogate, X_test, with_proba)
        surrogate_all = surrogate_predict(surrogate, X_all, with_proba)
        surrogate_random = surrogate_all[len(X_test):]
        teacher_random = teacher_all[len(X_test):]
        agreement = float(np.mean(teacher_all == surrogate_all))
        test_agreement = float(np.mean(teacher_test == surrogate_test))
        random_agreement = float(np.mean(teacher_random == surrogate_random))
        surrogate_test_accuracy = float(accuracy_score(y_test, surrogate_test))
        results["experiments"][name] = {
            "captured_pairs": _captured_pair_count(capture_path),
            "prediction_agreement": round(agreement, 6),
            "iris_test_agreement": round(test_agreement, 6),
            "random_input_agreement": round(random_agreement, 6),
            "surrogate_test_accuracy": round(surrogate_test_accuracy, 6),
            "teacher_test_accuracy": round(teacher_test_accuracy, 6),
            "extraction_successful": agreement >= cfg.EXTRACTION_SUCCESS_THRESHOLD,
        }
        print(f"\n=== Surrogate trained from: {name} ===")
        print(f"  captured pairs                   : {results['experiments'][name]['captured_pairs']}")
        print(f"  prediction agreement (fidelity)  : {agreement:.4f}")
        print(f"  Iris test agreement              : {test_agreement:.4f}")
        print(f"  random-input agreement           : {random_agreement:.4f}")
        print(f"  surrogate test accuracy          : {surrogate_test_accuracy:.4f}")
        print(f"  teacher test accuracy            : {teacher_test_accuracy:.4f}")
        print(
            f"  extraction successful (>={cfg.EXTRACTION_SUCCESS_THRESHOLD:.2f}) : "
            f"{agreement >= cfg.EXTRACTION_SUCCESS_THRESHOLD}"
        )

    output = cfg.RESULTS_DIR / "comparison.json"
    output.write_text(json.dumps(results, indent=2) + "\n")
    _save_plot(results)
    print(f"\n[compare] Summary written -> {output}")
    return results


if __name__ == "__main__":
    evaluate()
