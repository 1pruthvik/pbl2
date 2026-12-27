"""Demonstrate the normal HTTP rate limiter without changing the attack log.

Run after training the teacher:
    python src/defense_demo.py

A temporary local API allows three successful queries per client per minute.
The demo sends five queries from one client and one from another, then saves
the observed statuses in results/rate_limit_demo.json.
"""

import json
import sys
import tempfile
import threading
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import requests

import config as cfg
from src import api_server
from src.query_monitor import QueryMonitor


def run_rate_limit_demo():
    limit = 3
    with tempfile.TemporaryDirectory() as directory:
        server = api_server.create_server(
            port=0,
            monitor=QueryMonitor(rate_limit_per_minute=limit),
            log_path=Path(directory) / "rate_limit_queries.csv",
        )
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        base = f"http://127.0.0.1:{server.server_address[1]}"
        try:
            # Wait for the listening socket without adding a long startup delay.
            for _ in range(50):
                try:
                    if requests.get(f"{base}/health", timeout=1).status_code == 200:
                        break
                except requests.RequestException:
                    time.sleep(0.02)
            statuses = []
            for _ in range(5):
                response = requests.post(
                    f"{base}/predict",
                    json={"features": [5.1, 3.5, 1.4, 0.2]},
                    headers={"X-Client-Id": "demo-client"},
                    timeout=5,
                )
                statuses.append(response.status_code)
            other = requests.post(
                f"{base}/predict",
                json={"features": [5.1, 3.5, 1.4, 0.2]},
                headers={"X-Client-Id": "other-client"},
                timeout=5,
            ).status_code
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    report = {
        "rate_limit_per_minute": limit,
        "demo_client_statuses": statuses,
        "other_client_status": other,
        "expected": "three 200 responses, then two 429 responses; other client remains allowed",
    }
    output = cfg.RESULTS_DIR / "rate_limit_demo.json"
    output.write_text(json.dumps(report, indent=2) + "\n")
    print("=== DEFENSE: HTTP rate-limit demonstration ===")
    print(f"  demo client statuses : {statuses}")
    print(f"  other client status  : {other}")
    print(f"  report saved -> {output}")
    if statuses != [200, 200, 200, 429, 429] or other != 200:
        raise RuntimeError(f"Unexpected rate-limit demonstration result: {report}")
    return report


if __name__ == "__main__":
    run_rate_limit_demo()
