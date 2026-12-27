"""Query-behaviour monitoring and per-client API rate limiting.

This is a transparent teaching implementation of the defense side of the
project.  It observes API traffic only: query volume, rolling rate, input-space
coverage, nearest-neighbour density, and label entropy.  It does not inspect the
teacher's parameters.

PRADA (Juuti et al., 2019) is a useful related work reference: it detects
extraction by analysing distributions of consecutive API queries.  This module
implements simpler, explainable heuristics rather than claiming to reproduce
PRADA's learned detector.
"""

import csv
import json
import math
import sys
import time
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import numpy as np

import config as cfg


@dataclass
class QueryMonitor:
    """Stateful monitor; callers should serialize request/check/record sequences."""

    rate_limit_per_minute: int | None = cfg.RATE_LIMIT_PER_MINUTE
    rate_window_seconds: float = cfg.RATE_WINDOW_SECONDS
    alert_total_queries: int = cfg.ALERT_TOTAL_QUERIES
    alert_low_diversity: float = cfg.ALERT_LOW_DIVERSITY

    history: list = field(default_factory=list)
    per_client_count: Counter = field(default_factory=Counter)
    successful_per_client_count: Counter = field(default_factory=Counter)
    denied_per_client_count: Counter = field(default_factory=Counter)
    alerts: list = field(default_factory=list)
    _client_times: dict = field(default_factory=lambda: defaultdict(deque))
    _volume_alerted: set = field(default_factory=set)
    _rate_alerted: set = field(default_factory=set)

    @staticmethod
    def _time(now):
        return time.time() if now is None else float(now)

    def _prune(self, client_id, now):
        times = self._client_times[client_id]
        cutoff = now - self.rate_window_seconds
        while times and times[0] <= cutoff:
            times.popleft()
        if not times:
            self._rate_alerted.discard(client_id)
        return times

    def check_rate(self, client_id, now=None):
        """Return ``(allowed, reason)`` without recording a query.

        The API holds its request lock while checking, predicting, and recording,
        so concurrent requests cannot both pass the same rate-limit check.
        """
        if self.rate_limit_per_minute is None or self.rate_limit_per_minute <= 0:
            return True, "ok"
        now = self._time(now)
        times = self._prune(client_id, now)
        if len(times) >= self.rate_limit_per_minute:
            if client_id not in self._rate_alerted:
                self.alerts.append(
                    f"RATE_LIMIT: client={client_id} reached "
                    f"{self.rate_limit_per_minute} queries/{self.rate_window_seconds:g}s"
                )
                self._rate_alerted.add(client_id)
            return False, "rate limit exceeded (HTTP 429)"
        return True, "ok"

    def record(self, client_id, features, label=None, now=None, status="ok"):
        """Record one observed request and update volume/rate statistics."""
        now = self._time(now)
        features = tuple(float(x) for x in features)
        if len(features) != 4:
            raise ValueError("A query must contain exactly four features")
        label = None if label is None else int(label)
        self.history.append(
            {
                "timestamp": now,
                "client": client_id,
                "features": features,
                "label": label,
                "status": status,
            }
        )
        self.per_client_count[client_id] += 1
        if status == "ok":
            self.successful_per_client_count[client_id] += 1
            self._client_times[client_id].append(now)
            count = self.successful_per_client_count[client_id]
            if count > self.alert_total_queries and client_id not in self._volume_alerted:
                self.alerts.append(
                    f"VOLUME: client={client_id} made {count} successful queries"
                )
                self._volume_alerted.add(client_id)
        else:
            self.denied_per_client_count[client_id] += 1

    def observe(self, client_id, features, label=None, now=None, status="ok"):
        """Convenience method for tests/replays: check, then record if allowed."""
        if status != "ok":
            self.record(client_id, features, label, now=now, status=status)
            return False, "request was not allowed"
        allowed, reason = self.check_rate(client_id, now=now)
        if not allowed:
            self.record(client_id, features, label, now=now, status="rate_limited")
            return False, reason
        self.record(client_id, features, label, now=now, status="ok")
        return True, "ok"

    @staticmethod
    def _max_window_count(timestamps, window_seconds):
        if not timestamps:
            return 0
        ordered = sorted(timestamps)
        left = 0
        maximum = 0
        for right, timestamp in enumerate(ordered):
            while ordered[left] <= timestamp - window_seconds:
                left += 1
            maximum = max(maximum, right - left + 1)
        return maximum

    def _metrics(self, records):
        if not records:
            return {
                "successful_queries": 0,
                "grid_coverage": 0.0,
                "mean_nn_distance": None,
                "label_entropy_bits": 0.0,
                "max_queries_per_window": 0,
            }
        successful = [r for r in records if r["status"] == "ok"]
        features = np.asarray([r["features"] for r in successful], dtype=float)
        labels = [r["label"] for r in successful if r["label"] is not None]
        timestamps = [r["timestamp"] for r in successful]

        if len(features):
            lo = np.asarray([r[0] for r in cfg.FEATURE_RANGES], dtype=float)
            hi = np.asarray([r[1] for r in cfg.FEATURE_RANGES], dtype=float)
            normalized = (features - lo) / (hi - lo)
            bins = 4
            # Four bins per feature => at most 256 distinct cells.
            indices = np.floor(normalized * bins).astype(int)
            indices = np.clip(indices, 0, bins - 1)
            cells = {tuple(row) for row in indices}
            coverage = len(cells) / float(bins**4)

            if len(features) >= 2:
                # A bounded sample keeps log analysis inexpensive for thousands
                # of queries while preserving the density signal.
                sample_size = min(len(features), 300)
                sample_indices = np.unique(
                    np.linspace(0, len(features) - 1, sample_size).astype(int)
                )
                sample = normalized[sample_indices]
                distances = np.linalg.norm(sample[:, None, :] - sample[None, :, :], axis=2)
                np.fill_diagonal(distances, np.inf)
                nn_distance = float(np.mean(np.min(distances, axis=1)))
            else:
                nn_distance = None
        else:
            coverage = 0.0
            nn_distance = None

        if labels:
            counts = Counter(labels)
            total = sum(counts.values())
            entropy = -sum((count / total) * math.log2(count / total) for count in counts.values())
        else:
            entropy = 0.0

        return {
            "successful_queries": len(successful),
            "grid_coverage": round(float(coverage), 6),
            "mean_nn_distance": None if nn_distance is None else round(nn_distance, 6),
            "label_entropy_bits": round(float(entropy), 6),
            "max_queries_per_window": self._max_window_count(
                timestamps, self.rate_window_seconds
            ),
        }

    def report(self):
        """Return JSON-serializable global and per-client detection metrics."""
        clients = sorted(set(self.per_client_count) | set(self.successful_per_client_count))
        per_client = {}
        for client in clients:
            records = [r for r in self.history if r["client"] == client]
            metrics = self._metrics(records)
            metrics.update(
                {
                    "total_queries": self.per_client_count[client],
                    "denied_queries": self.denied_per_client_count[client],
                }
            )
            per_client[client] = metrics
            if (
                metrics["successful_queries"] >= self.alert_total_queries
                and metrics["grid_coverage"] < self.alert_low_diversity
            ):
                alert = (
                    f"LOW_DIVERSITY: client={client} coverage="
                    f"{metrics['grid_coverage']:.3f}"
                )
                if alert not in self.alerts:
                    self.alerts.append(alert)

        global_metrics = self._metrics(self.history)
        global_metrics.update(
            {
                "total_queries": len(self.history),
                "denied_queries": sum(self.denied_per_client_count.values()),
                "per_client": per_client,
                "alerts": list(self.alerts),
            }
        )
        return global_metrics


def analyze_log_csv(path=cfg.QUERY_LOG_PATH, save_report=True):
    """Replay a persisted API access log and print/write a defense report."""
    path = Path(path)
    print(f"\n=== DEFENSE: query-behaviour analysis ({path.name}) ===")
    if not path.exists():
        print("  (no query log found)")
        return None

    monitor = QueryMonitor(rate_limit_per_minute=None)  # analyze observed traffic
    with path.open(newline="") as handle:
        for row in csv.DictReader(handle):
            features = [float(row[f"f{i}"]) for i in range(4)]
            label = int(row["label"]) if row.get("label", "") else None
            monitor.record(
                row.get("client", "unknown"),
                features,
                label,
                now=float(row["timestamp"]),
                status=row.get("status", "ok") or "ok",
            )

    if not monitor.history:
        print("  (no queries logged)")
        return None

    report = monitor.report()
    print(f"  total requests      : {report['total_queries']}")
    print(f"  successful requests : {report['successful_queries']}")
    print(f"  denied requests     : {report['denied_queries']}")
    print(f"  grid coverage       : {report['grid_coverage']} (low => focused probing)")
    print(f"  mean NN distance    : {report['mean_nn_distance']} (low => dense/clustered)")
    print(f"  label entropy (bits): {report['label_entropy_bits']} (3 classes max 1.585)")
    print(f"  max queries/window  : {report['max_queries_per_window']}")
    for client, metrics in report["per_client"].items():
        print(
            f"  client {client}: total={metrics['total_queries']}, "
            f"coverage={metrics['grid_coverage']}, "
            f"max/window={metrics['max_queries_per_window']}"
        )
    if report["alerts"]:
        print("  ALERTS:")
        for alert in report["alerts"][:20]:
            print(f"    - {alert}")
        if len(report["alerts"]) > 20:
            print(f"    ... ({len(report['alerts'])} total)")
    else:
        print("  no alerts raised")

    if save_report:
        report_path = cfg.RESULTS_DIR / "defense_report.json"
        report_path.write_text(json.dumps(report, indent=2) + "\n")
        print(f"  report saved -> {report_path}")
    return report


if __name__ == "__main__":
    analyze_log_csv()
