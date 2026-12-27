"""Simulated black-box extraction client (the adversary side of the demo).

The client knows only the public four-feature schema and the HTTP response
format.  It generates its own inputs, calls the API, and stores the returned
input/output pairs.  It does not import the teacher trainer, load the teacher
joblib file, or read the original Iris training labels.

Two output regimes are supported:
  * label:  hard class labels only
  * proba:  full class-probability vectors (confidence leakage)

The default strategy combines uniform random queries with uncertainty-guided
active queries.  Set ``strategy='random'`` for a random-only baseline.
"""

import argparse
import csv
import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import numpy as np
import requests

import config as cfg
from src.train_surrogate import (
    surrogate_probabilities,
    train_surrogate_model,
)


def _random_queries(n, rng):
    lo = np.asarray([r[0] for r in cfg.FEATURE_RANGES], dtype=float)
    hi = np.asarray([r[1] for r in cfg.FEATURE_RANGES], dtype=float)
    return rng.uniform(lo, hi, size=(int(n), 4))


def _request(base_url, mode, features, client_id, session):
    """Return ``(JSON payload or None, HTTP status)`` for one API query."""
    endpoint = "predict_proba" if mode == "proba" else "predict"
    try:
        response = session.post(
            f"{base_url}/{endpoint}",
            json={"features": np.asarray(features).tolist()},
            headers={"X-Client-Id": client_id},
            timeout=5,
        )
    except requests.RequestException:
        return None, 0
    if response.status_code != 200:
        return None, response.status_code
    try:
        return response.json(), 200
    except ValueError:
        return None, response.status_code


def _to_row(features, payload, mode):
    features = [float(x) for x in features]
    if mode == "proba":
        probabilities = [float(x) for x in payload["probabilities"]]
        return features + probabilities + [int(payload["prediction"])]
    return features + [int(payload["prediction"])]


def _targets(rows, mode):
    if mode == "proba":
        # The final column is the hard label and is deliberately not used as a
        # surrogate target when probability vectors are available.
        return np.asarray([row[4:7] for row in rows], dtype=float)
    return np.asarray([row[4] for row in rows], dtype=int)


def _save_csv(rows, path, mode):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        if mode == "proba":
            writer.writerow(
                cfg.FEATURE_NAMES
                + [f"p_{name}" for name in cfg.CLASS_NAMES]
                + ["label"]
            )
        else:
            writer.writerow(cfg.FEATURE_NAMES + ["label"])
        writer.writerows(rows)


def _write_metadata(path, mode, strategy, requested_random, requested_adaptive,
                    rows, failures, rate_limited, client_id):
    metadata = {
        "mode": mode,
        "strategy": strategy,
        "client_id": client_id,
        "random_queries_requested": int(requested_random),
        "adaptive_queries_requested": int(requested_adaptive),
        "pairs_collected": len(rows),
        "failed_requests": int(failures),
        "rate_limited": bool(rate_limited),
        "original_training_labels_used": False,
        "original_model_parameters_used": False,
    }
    Path(path).with_suffix(".json").write_text(json.dumps(metadata, indent=2) + "\n")


def collect(
    base_url,
    mode,
    n_random,
    n_adaptive,
    out_csv,
    client_id=None,
    seed=0,
    strategy="random+adaptive",
    batch_size=None,
):
    """Collect API pairs and save them as the surrogate's training CSV.

    Returns the CSV path.  A rate-limited response stops the attack attempt so
    a production-like API is not flooded with guaranteed-failing requests.
    """
    if mode not in {"label", "proba"}:
        raise ValueError("mode must be 'label' or 'proba'")
    if strategy not in {"random", "random+adaptive"}:
        raise ValueError("strategy must be 'random' or 'random+adaptive'")
    client_id = client_id or f"attacker-{mode}"
    batch_size = batch_size or cfg.ADAPTIVE_BATCH
    rng = np.random.default_rng(seed)
    rows = []
    failures = 0
    rate_limited = False
    adaptive_attempted = 0

    with requests.Session() as session:
        def send(features):
            nonlocal failures, rate_limited
            payload, status = _request(base_url, mode, features, client_id, session)
            if payload is None:
                failures += 1
                if status == 429:
                    rate_limited = True
                return False
            rows.append(_to_row(features, payload, mode))
            return True

        print(
            f"[client:{mode}] Phase 1 - {n_random} random black-box queries ...",
            flush=True,
        )
        random_queries = _random_queries(n_random, rng)
        for index, features in enumerate(random_queries):
            send(features)
            if rate_limited:
                break
            if (index + 1) % 500 == 0:
                print(f"  collected {len(rows)} pairs so far", flush=True)

        if strategy == "random+adaptive" and n_adaptive > 0 and not rate_limited:
            if len(rows) < 20:
                print("[client] Not enough pairs for adaptive query generation; skipping.")
            else:
                print(
                    f"[client:{mode}] Phase 2 - {n_adaptive} adaptive queries "
                    f"(uncertainty sampling, batch={batch_size}) ...",
                    flush=True,
                )
                # A large pool lets each round choose new, uncertain points.
                pool = _random_queries(max(1000, n_adaptive * 10), rng)
                while adaptive_attempted < n_adaptive and not rate_limited:
                    if len(pool) == 0:
                        pool = _random_queries(max(1000, n_adaptive * 10), rng)
                    Xc = np.asarray([row[:4] for row in rows], dtype=float)
                    yc = _targets(rows, mode)
                    temporary = train_surrogate_model(
                        Xc,
                        yc,
                        with_proba=(mode == "proba"),
                        silent=True,
                        n_estimators=cfg.N_ESTIMATORS_ADAPTIVE,
                    )
                    probabilities = surrogate_probabilities(
                        temporary, pool, with_proba=(mode == "proba")
                    )
                    uncertainty = 1.0 - probabilities.max(axis=1)
                    count = min(batch_size, n_adaptive - adaptive_attempted, len(pool))
                    selected_indices = np.argsort(uncertainty)[:count]
                    selected = pool[selected_indices]
                    pool = np.delete(pool, selected_indices, axis=0)
                    for features in selected:
                        send(features)
                        adaptive_attempted += 1
                        if rate_limited:
                            break

    _save_csv(rows, out_csv, mode)
    _write_metadata(
        out_csv,
        mode,
        strategy,
        n_random,
        n_adaptive if strategy == "random+adaptive" else 0,
        rows,
        failures,
        rate_limited,
        client_id,
    )
    if not rows:
        raise RuntimeError("The API returned no usable input/output pairs")
    print(
        f"[client:{mode}] Collected {len(rows)} input-output pairs "
        f"({failures} failed requests) -> {out_csv}",
        flush=True,
    )
    return out_csv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", nargs="?", default="label", choices=["label", "proba"])
    parser.add_argument("--random", type=int, default=cfg.N_QUERIES_RANDOM)
    parser.add_argument("--adaptive", type=int, default=cfg.N_QUERIES_ADAPTIVE)
    parser.add_argument("--strategy", default="random+adaptive", choices=["random", "random+adaptive"])
    parser.add_argument("--client-id", default=None)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    base = f"http://{cfg.API_HOST}:{cfg.API_PORT}"
    output = cfg.CAPTURED_PROBA_CSV if args.mode == "proba" else cfg.CAPTURED_LABEL_CSV
    collect(
        base,
        args.mode,
        args.random,
        args.adaptive,
        output,
        client_id=args.client_id,
        seed=args.seed,
        strategy=args.strategy,
    )


if __name__ == "__main__":
    main()
