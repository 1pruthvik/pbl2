"""Local black-box prediction API for the owner's teacher model.

Endpoints
---------
POST /predict        -> prediction and class label only
POST /predict_proba  -> prediction, class label, and all class probabilities
GET  /health         -> service health (no model information)

The service is deliberately local and authorized.  It logs every request for
the defense analysis and returns HTTP 429 when a client exceeds its rate limit.
"""

import csv
import json
import math
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import joblib
import numpy as np

import config as cfg
from src.query_monitor import QueryMonitor


LOG_FIELDS = (
    ["timestamp_iso", "timestamp", "client", "endpoint", "status"]
    + [f"f{i}" for i in range(4)]
    + ["label"]
    + [f"p_{name}" for name in cfg.CLASS_NAMES]
)


class PredictionService:
    """Thread-safe prediction, rate-limit, and access-log operation."""

    def __init__(self, model, monitor=None, log_path=cfg.QUERY_LOG_PATH):
        self.model = model
        self.monitor = monitor or QueryMonitor()
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._request_lock = threading.RLock()
        self._log_lock = threading.Lock()

    def _append_log(self, client_id, features, label, proba, status, endpoint, timestamp):
        row = {
            "timestamp_iso": datetime.fromtimestamp(timestamp, timezone.utc).isoformat(),
            "timestamp": f"{timestamp:.6f}",
            "client": client_id,
            "endpoint": endpoint,
            "status": status,
            "label": "" if label is None else int(label),
        }
        row.update({f"f{i}": f"{float(value):.8f}" for i, value in enumerate(features)})
        for index, name in enumerate(cfg.CLASS_NAMES):
            row[f"p_{name}"] = "" if proba is None else f"{float(proba[index]):.8f}"
        with self._log_lock:
            needs_header = not self.log_path.exists() or self.log_path.stat().st_size == 0
            with self.log_path.open("a", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=LOG_FIELDS)
                if needs_header:
                    writer.writeheader()
                writer.writerow(row)

    def handle(self, client_id, features, include_proba=False, endpoint="/predict"):
        """Process one validated request and return ``(HTTP status, payload)``."""
        features = [float(x) for x in features]
        timestamp = time.time()
        # Keep check -> predict -> record atomic with respect to other requests
        # from the same service, making the sliding-window limit race-free.
        with self._request_lock:
            allowed, reason = self.monitor.check_rate(client_id, now=timestamp)
            if not allowed:
                self.monitor.record(
                    client_id, features, None, now=timestamp, status="rate_limited"
                )
                self._append_log(
                    client_id, features, None, None, "rate_limited", endpoint, timestamp
                )
                return 429, {"error": reason}

            X = np.asarray(features, dtype=float).reshape(1, 4)
            if include_proba:
                # For a RandomForestClassifier, argmax(mean probability) is the
                # same class as predict(); compute only one tree traversal.
                probabilities = np.asarray(self.model.predict_proba(X)[0], dtype=float)
                prediction = int(self.model.classes_[np.argmax(probabilities)])
            else:
                prediction = int(self.model.predict(X)[0])
                probabilities = None
            self.monitor.record(client_id, features, prediction, now=timestamp, status="ok")
            self._append_log(
                client_id,
                features,
                prediction,
                probabilities if include_proba else None,
                "ok",
                endpoint,
                timestamp,
            )

        payload = {
            "prediction": prediction,
            "label": cfg.CLASS_NAMES[prediction],
        }
        if include_proba:
            payload["probabilities"] = [round(float(p), 8) for p in probabilities]
        return 200, payload


class PredictionHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    # Avoid delayed-ACK stalls when many small local HTTP requests are sent.
    disable_nagle_algorithm = True

    def log_message(self, *args):
        # Keep the experimental console readable; requests are in the CSV log.
        pass

    def _send(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _client_id(self):
        return self.headers.get("X-Client-Id", self.client_address[0])

    def _features(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(raw, dict):
                return None
            features = raw.get("features")
            if not isinstance(features, (list, tuple)) or len(features) != 4:
                raise ValueError
            features = [float(value) for value in features]
            if not all(math.isfinite(value) for value in features):
                raise ValueError
            return features
        except (ValueError, TypeError, json.JSONDecodeError):
            return None

    def do_GET(self):
        if urlsplit(self.path).path == "/health":
            self._send(200, {"status": "ok", "service": "iris-teacher-api"})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        endpoint = urlsplit(self.path).path.rstrip("/") or "/"
        if endpoint not in {"/predict", "/predict_proba"}:
            self._send(404, {"error": "not found"})
            return
        features = self._features()
        if features is None:
            self._send(
                400,
                {"error": 'expected JSON {"features":[f0,f1,f2,f3]} with four finite numbers'},
            )
            return
        status, payload = self.server.service.handle(
            self._client_id(),
            features,
            include_proba=endpoint == "/predict_proba",
            endpoint=endpoint,
        )
        self._send(status, payload)


def create_server(host=cfg.API_HOST, port=cfg.API_PORT, model=None, monitor=None, log_path=cfg.QUERY_LOG_PATH):
    """Create (but do not start) a configured prediction HTTP server."""
    if model is None:
        model = joblib.load(cfg.TEACHER_MODEL_PATH)
    if monitor is None:
        monitor = QueryMonitor()
    server = PredictionHTTPServer((host, port), Handler)
    server.service = PredictionService(model, monitor=monitor, log_path=log_path)
    return server


def run_server(host=cfg.API_HOST, port=cfg.API_PORT):
    """Run a standalone local API; used by the README curl examples."""
    server = create_server(host=host, port=port)
    print(f"[api] Prediction API listening on http://{host}:{port}", flush=True)
    print("[api]   POST /predict       (label only)", flush=True)
    print("[api]   POST /predict_proba (with confidence)", flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
