"""Local web dashboard server for the ModelGuard research interface.

This process serves the built React interface and a small JSON API.  It is
intentionally a local research tool: it reads saved owner-side results and can
start the authorized Iris experiment.  It does not expose the training split.

Run after building the UI:
    python src/dashboard_server.py
"""

import json
import mimetypes
import os
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import config as cfg

UI_DIST = ROOT / "ui" / "dist"
RESULTS_DIR = ROOT / "results"
RESULTS_DIR.mkdir(exist_ok=True)

_jobs = {}
_jobs_lock = threading.Lock()
_model = None
_model_lock = threading.Lock()


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def read_json(name):
    path = RESULTS_DIR / name
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return {}


def dashboard_payload():
    """Return only saved result files; no training data or model parameters."""
    return {
        "teacher": read_json("teacher_metrics.json"),
        "comparison": read_json("comparison.json"),
        "defense": read_json("defense_report.json"),
        "rateLimit": read_json("rate_limit_demo.json"),
        "run": read_json("run_metadata.json"),
        "generatedAt": utc_now(),
        "hasResults": (RESULTS_DIR / "comparison.json").exists(),
    }


def public_job(job):
    return {
        "id": job["id"],
        "status": job["status"],
        "quick": job["quick"],
        "strategy": job["strategy"],
        "startedAt": job["startedAt"],
        "finishedAt": job.get("finishedAt"),
        "logTail": job.get("logTail", ""),
        "error": job.get("error"),
    }


def start_experiment(quick=True, strategy="random+adaptive"):
    with _jobs_lock:
        active = [job for job in _jobs.values() if job["status"] == "running"]
        if active:
            return None, (409, {"error": "An experiment is already running"})
        job_id = f"run-{uuid.uuid4().hex[:10]}"
        log_path = RESULTS_DIR / f"dashboard_{job_id}.log"
        command = [
            sys.executable,
            str(ROOT / "src" / "run_experiment.py"),
            "--strategy",
            strategy,
        ]
        if quick:
            command.append("--quick")
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        log_handle = log_path.open("w")
        try:
            process = subprocess.Popen(
                command,
                cwd=ROOT,
                stdout=log_handle,
                stderr=subprocess.STDOUT,
                env=env,
            )
        except OSError as exc:
            log_handle.close()
            return None, (500, {"error": f"Could not start experiment: {exc}"})
        job = {
            "id": job_id,
            "status": "running",
            "quick": bool(quick),
            "strategy": strategy,
            "startedAt": utc_now(),
            "process": process,
            "log_handle": log_handle,
            "log_path": log_path,
        }
        _jobs[job_id] = job
    return public_job(job), (202, public_job(job))


def job_status(job_id):
    with _jobs_lock:
        job = _jobs.get(job_id)
        if job is None:
            return None, (404, {"error": "Unknown experiment job"})
        process = job["process"]
        if job["status"] == "running" and process.poll() is not None:
            job["status"] = "completed" if process.returncode == 0 else "failed"
            job["finishedAt"] = utc_now()
            try:
                job["log_handle"].close()
            except OSError:
                pass
        if job["status"] == "running":
            try:
                job["log_handle"].flush()
            except OSError:
                pass
        try:
            lines = job["log_path"].read_text(errors="replace").splitlines()
            job["logTail"] = "\n".join(lines[-35:])
        except OSError:
            job["logTail"] = ""
        if job["status"] == "failed":
            job["error"] = f"Experiment exited with code {process.returncode}"
        return public_job(job), (200, public_job(job))


def get_model():
    global _model
    with _model_lock:
        if _model is None:
            import joblib

            _model = joblib.load(cfg.TEACHER_MODEL_PATH)
        return _model


def predict(features, include_proba=False):
    import numpy as np

    values = [float(value) for value in features]
    if len(values) != 4 or not all(np.isfinite(values)):
        raise ValueError("Expected four finite feature values")
    model = get_model()
    X = np.asarray(values, dtype=float).reshape(1, 4)
    if include_proba:
        probabilities = np.asarray(model.predict_proba(X)[0], dtype=float)
        prediction = int(model.classes_[np.argmax(probabilities)])
        return {
            "prediction": prediction,
            "label": cfg.CLASS_NAMES[prediction],
            "probabilities": [round(float(value), 8) for value in probabilities],
        }
    prediction = int(model.predict(X)[0])
    return {"prediction": prediction, "label": cfg.CLASS_NAMES[prediction]}


def run_defense_demo():
    """Run the standalone rate-limit demonstration and return its fresh report."""
    try:
        completed = subprocess.run(
            [sys.executable, str(ROOT / "src" / "defense_demo.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=45,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, "Defense demo timed out"
    if completed.returncode != 0:
        return False, completed.stderr.strip() or completed.stdout.strip()
    return True, read_json("rate_limit_demo.json")


class DashboardHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 1_000_000:
                return None
            raw = self.rfile.read(length) or b"{}"
            value = json.loads(raw)
            return value if isinstance(value, dict) else None
        except (ValueError, json.JSONDecodeError):
            return None

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/health":
            return self._send_json(200, {"status": "ok", "service": "modelguard-dashboard"})
        if path == "/api/dashboard":
            return self._send_json(200, dashboard_payload())
        if path.startswith("/api/experiments/status"):
            job_id = parse_qs(urlsplit(self.path).query).get("id", [""])[0]
            _, (status, payload) = job_status(job_id)
            return self._send_json(status, payload)
        if path.startswith("/api/download/"):
            name = path.rsplit("/", 1)[-1]
            allowed = {
                "comparison.json",
                "defense_report.json",
                "teacher_metrics.json",
                "rate_limit_demo.json",
            }
            if name not in allowed or not (RESULTS_DIR / name).exists():
                return self._send_json(404, {"error": "Report not found"})
            body = (RESULTS_DIR / name).read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Disposition", f'attachment; filename="{name}"')
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path in {"/README.md", "/LITERATURE_SURVEY.md"}:
            document = ROOT / path.lstrip("/")
            body = document.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/markdown; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(body)
            return
        if path.startswith("/api/"):
            return self._send_json(404, {"error": "API route not found"})
        return self._serve_static(path)

    def do_HEAD(self):
        """Support simple health checks and asset probes without a response body."""
        path = urlsplit(self.path).path
        if path == "/api/health":
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if path.startswith("/api/"):
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if path in {"/README.md", "/LITERATURE_SURVEY.md"}:
            file_path = ROOT / path.lstrip("/")
        else:
            relative = "index.html" if path in {"", "/"} else path.lstrip("/")
            file_path = (UI_DIST / relative).resolve()
            try:
                file_path.relative_to(UI_DIST.resolve())
            except ValueError:
                file_path = UI_DIST / "index.html"
        if file_path.is_file():
            self.send_response(200)
            self.send_header("Content-Type", mimetypes.guess_type(str(file_path))[0] or "application/octet-stream")
            self.send_header("Content-Length", str(file_path.stat().st_size))
            self.end_headers()
        else:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()

    def do_POST(self):
        path = urlsplit(self.path).path
        body = self._read_json()
        if body is None:
            return self._send_json(400, {"error": "Expected a JSON object"})
        if path == "/api/experiments/run":
            strategy = body.get("strategy", "random+adaptive")
            if strategy not in {"random+adaptive", "random"}:
                return self._send_json(400, {"error": "Unsupported query strategy"})
            quick = bool(body.get("quick", True))
            _, (status, payload) = start_experiment(quick=quick, strategy=strategy)
            return self._send_json(status, payload)
        if path == "/api/experiments/status":
            _, (status, payload) = job_status(body.get("id", ""))
            return self._send_json(status, payload)
        if path == "/api/predict":
            features = body.get("features")
            if not isinstance(features, list):
                return self._send_json(400, {"error": "features must be a list"})
            try:
                result = predict(features, include_proba=bool(body.get("includeProba", False)))
            except (ValueError, TypeError, OSError) as exc:
                return self._send_json(400, {"error": str(exc)})
            return self._send_json(200, result)
        if path == "/api/defense/demo":
            ok, result = run_defense_demo()
            return self._send_json(200 if ok else 500, result if ok else {"error": result})
        return self._send_json(404, {"error": "API route not found"})

    def _serve_static(self, path):
        if not UI_DIST.exists():
            return self._send_json(503, {"error": "UI has not been built; run npm run build in ui/"})
        relative = "index.html" if path in {"", "/"} else path.lstrip("/")
        candidate = (UI_DIST / relative).resolve()
        try:
            candidate.relative_to(UI_DIST.resolve())
        except ValueError:
            return self._send_json(403, {"error": "Invalid path"})
        if not candidate.is_file():
            # The dashboard uses state-based navigation, but fallback to the SPA
            # entry point makes direct refreshes and future routes work too.
            candidate = UI_DIST / "index.html"
        body = candidate.read_bytes()
        content_type = mimetypes.guess_type(str(candidate))[0] or "application/octet-stream"
        if candidate.name == "index.html":
            content_type = "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache" if candidate.name == "index.html" else "public, max-age=3600")
        self.end_headers()
        self.wfile.write(body)


class DashboardServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def run_server():
    host = "0.0.0.0"
    port = int(os.environ.get("DASHBOARD_PORT", "8100"))
    server = DashboardServer((host, port), DashboardHandler)
    print(f"ModelGuard dashboard listening on http://{host}:{port}", flush=True)
    print(f"Serving UI from {UI_DIST}", flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
