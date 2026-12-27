"""Unit and local integration tests for the extraction demonstration."""

import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
import requests
from sklearn.datasets import load_iris
from sklearn.ensemble import RandomForestClassifier

import config as cfg
from src.api_server import PredictionService, create_server
from src.query_monitor import QueryMonitor
from src.train_surrogate import (
    surrogate_predict,
    surrogate_probabilities,
    train_surrogate_model,
)


class SurrogateTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(11)
        self.X = rng.uniform(0, 1, size=(300, 4))
        # A simple target makes the test fast and deterministic.
        self.y = ((self.X[:, 0] + self.X[:, 1]) > 1.0).astype(int)
        self.teacher = RandomForestClassifier(
            n_estimators=40, random_state=3, n_jobs=1
        ).fit(self.X, self.y)

    def test_hard_label_surrogate_learns_from_captured_labels(self):
        captured = self.teacher.predict(self.X)
        surrogate = train_surrogate_model(
            self.X, captured, with_proba=False, silent=True, n_estimators=60
        )
        predictions = surrogate_predict(surrogate, self.X, with_proba=False)
        self.assertGreater(np.mean(predictions == captured), 0.85)

    def test_probability_surrogate_learns_soft_targets(self):
        captured = self.teacher.predict_proba(self.X)
        surrogate = train_surrogate_model(
            self.X, captured, with_proba=True, silent=True, n_estimators=60
        )
        probabilities = surrogate_probabilities(surrogate, self.X, with_proba=True)
        self.assertEqual(probabilities.shape, captured.shape)
        self.assertTrue(np.allclose(probabilities.sum(axis=1), 1.0))
        predictions = surrogate_predict(surrogate, self.X, with_proba=True)
        self.assertGreater(np.mean(predictions == self.teacher.predict(self.X)), 0.85)


class MonitorTests(unittest.TestCase):
    def test_rate_limit_is_per_client_and_windowed(self):
        monitor = QueryMonitor(
            rate_limit_per_minute=2,
            rate_window_seconds=60,
            alert_total_queries=100,
        )
        features = [5.1, 3.5, 1.4, 0.2]
        self.assertTrue(monitor.check_rate("alice", now=0)[0])
        monitor.record("alice", features, 0, now=0)
        self.assertTrue(monitor.check_rate("alice", now=1)[0])
        monitor.record("alice", features, 0, now=1)
        self.assertFalse(monitor.check_rate("alice", now=2)[0])
        monitor.record("alice", features, None, now=2, status="rate_limited")
        self.assertTrue(monitor.check_rate("bob", now=2)[0])
        self.assertTrue(monitor.check_rate("alice", now=61)[0])
        report = monitor.report()
        self.assertEqual(report["per_client"]["alice"]["denied_queries"], 1)
        self.assertEqual(report["per_client"]["alice"]["successful_queries"], 2)


class APITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        X, y = load_iris(return_X_y=True)
        cls.model = RandomForestClassifier(
            n_estimators=20, random_state=4, n_jobs=1
        ).fit(X, y)
        cls.tempdir = tempfile.TemporaryDirectory()
        cls.server = create_server(
            port=0,
            model=cls.model,
            monitor=QueryMonitor(rate_limit_per_minute=None),
            log_path=Path(cls.tempdir.name) / "queries.csv",
        )
        cls.thread = threading.Thread(target=cls.server.serve_forever)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls.tempdir.cleanup()

    def test_label_and_probability_endpoints(self):
        features = [5.1, 3.5, 1.4, 0.2]
        label_response = requests.post(
            f"{self.base}/predict", json={"features": features}, timeout=5
        )
        self.assertEqual(label_response.status_code, 200)
        self.assertNotIn("probabilities", label_response.json())

        proba_response = requests.post(
            f"{self.base}/predict_proba", json={"features": features}, timeout=5
        )
        self.assertEqual(proba_response.status_code, 200)
        probabilities = proba_response.json()["probabilities"]
        self.assertEqual(len(probabilities), 3)
        self.assertAlmostEqual(sum(probabilities), 1.0, places=6)

    def test_malformed_requests_return_400(self):
        response = requests.post(f"{self.base}/predict", json=[1, 2, 3], timeout=5)
        self.assertEqual(response.status_code, 400)
        response = requests.post(
            f"{self.base}/predict", json={"features": [1, 2]}, timeout=5
        )
        self.assertEqual(response.status_code, 400)

    def test_service_rate_limit_and_client_isolation(self):
        with tempfile.TemporaryDirectory() as directory:
            service = PredictionService(
                self.model,
                monitor=QueryMonitor(rate_limit_per_minute=1),
                log_path=Path(directory) / "queries.csv",
            )
            features = [5.1, 3.5, 1.4, 0.2]
            self.assertEqual(service.handle("alice", features)[0], 200)
            self.assertEqual(service.handle("alice", features)[0], 429)
            self.assertEqual(service.handle("bob", features)[0], 200)


if __name__ == "__main__":
    unittest.main()
