"""Run the complete authorized Iris model-extraction study.

Usage:
    python src/run_experiment.py          # full experiment
    python src/run_experiment.py --quick  # smaller smoke-test experiment

The runner trains the owner model, starts a real local HTTP API, performs two
black-box extraction runs (label-only and probability outputs), trains two
surrogates, evaluates agreement, and analyses the API access log.  The API
server is shut down before the command exits.
"""

import argparse
import json
import sys
import threading
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import requests

import config as cfg
from src import api_server, compare_models, defense_demo, extraction_client
from src import query_monitor, train_surrogate, train_teacher


def _wait_for_api(base_url, timeout=20):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            response = requests.get(f"{base_url}/health", timeout=2)
            if response.status_code == 200:
                return True
        except requests.RequestException:
            pass
        time.sleep(0.1)
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="use fewer queries for a smoke test")
    parser.add_argument(
        "--strategy",
        choices=["random+adaptive", "random"],
        default="random+adaptive",
        help="query-generation strategy for both output modes",
    )
    parser.add_argument("--host", default=cfg.API_HOST)
    parser.add_argument("--port", type=int, default=cfg.API_PORT)
    args = parser.parse_args()

    n_random = 400 if args.quick else cfg.N_QUERIES_RANDOM
    n_adaptive = 200 if args.quick else cfg.N_QUERIES_ADAPTIVE
    if args.strategy == "random":
        n_adaptive = 0

    train_teacher.train_and_save()
    if cfg.QUERY_LOG_PATH.exists():
        cfg.QUERY_LOG_PATH.unlink()

    # A high cap is an experimental control: it lets the attacker collect enough
    # pairs to measure maximum fidelity in both output modes.  The normal API
    # default remains RATE_LIMIT_PER_MINUTE, and the log analysis still exposes
    # the volume/rate signals that a defender would use.
    monitor = query_monitor.QueryMonitor(
        rate_limit_per_minute=cfg.DEMO_RATE_LIMIT_PER_MINUTE
    )
    server = api_server.create_server(
        host=args.host,
        port=args.port,
        monitor=monitor,
        log_path=cfg.QUERY_LOG_PATH,
    )
    actual_port = server.server_address[1]
    base_url = f"http://{args.host}:{actual_port}"
    thread = threading.Thread(target=server.serve_forever, name="iris-prediction-api")
    thread.start()
    print(f"[run] Prediction API is up at {base_url} (black-box interface).", flush=True)
    print("[run] Demo rate cap is high only for fidelity measurement; see README.", flush=True)

    try:
        if not _wait_for_api(base_url):
            raise RuntimeError("Prediction API did not become healthy")

        for mode in ("label", "proba"):
            output = (
                cfg.CAPTURED_PROBA_CSV if mode == "proba" else cfg.CAPTURED_LABEL_CSV
            )
            extraction_client.collect(
                base_url,
                mode,
                n_random=n_random,
                n_adaptive=n_adaptive,
                out_csv=output,
                strategy=args.strategy,
            )
            X, y = train_surrogate.load_pairs(output, with_proba=(mode == "proba"))
            model_output = (
                cfg.SURROGATE_PROBA_PATH if mode == "proba" else cfg.SURROGATE_LABEL_PATH
            )
            train_surrogate.train_surrogate_model(
                X,
                y,
                with_proba=(mode == "proba"),
                out_path=model_output,
            )
            print()

        print("========== EVALUATION ==========", flush=True)
        compare_models.evaluate()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
        print("[run] Prediction API stopped.", flush=True)

    print("\n========== DEFENSE ==========", flush=True)
    query_monitor.analyze_log_csv()
    defense_demo.run_rate_limit_demo()

    metadata = {
        "quick": args.quick,
        "strategy": args.strategy,
        "random_queries_per_mode": n_random,
        "adaptive_queries_per_mode": n_adaptive,
        "demo_rate_limit_per_minute": cfg.DEMO_RATE_LIMIT_PER_MINUTE,
        "production_rate_limit_per_minute": cfg.RATE_LIMIT_PER_MINUTE,
        "results": str(cfg.RESULTS_DIR / "comparison.json"),
        "defense_report": str(cfg.RESULTS_DIR / "defense_report.json"),
    }
    (cfg.RESULTS_DIR / "run_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(
        "\n[run] Complete. Read results/comparison.json for fidelity and "
        "results/defense_report.json for query-behaviour signals.",
        flush=True,
    )


if __name__ == "__main__":
    main()
