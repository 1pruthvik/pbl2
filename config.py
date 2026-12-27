"""Shared settings for the local, authorized model-extraction experiment.

The extraction client is intentionally given only the public feature schema and
HTTP API contract.  The teacher's training split and serialized parameters are
used by the owner-side training/API/evaluation code, never by the client code.
"""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
MODELS_DIR = PROJECT_ROOT / "models"
DATA_DIR = PROJECT_ROOT / "data"
RESULTS_DIR = PROJECT_ROOT / "results"

for _directory in (MODELS_DIR, DATA_DIR, RESULTS_DIR):
    _directory.mkdir(exist_ok=True)

TEACHER_MODEL_PATH = MODELS_DIR / "teacher_model.joblib"
SURROGATE_LABEL_PATH = MODELS_DIR / "surrogate_label_only.joblib"
SURROGATE_PROBA_PATH = MODELS_DIR / "surrogate_with_proba.joblib"

QUERY_LOG_PATH = DATA_DIR / "query_log.csv"
CAPTURED_LABEL_CSV = DATA_DIR / "captured_label_only.csv"
CAPTURED_PROBA_CSV = DATA_DIR / "captured_with_proba.csv"

# Iris: four numeric features and three flower classes.
FEATURE_NAMES = ["sepal_length", "sepal_width", "petal_length", "petal_width"]
FEATURE_RANGES = [
    (4.3, 7.9),   # sepal length, cm (documented public query bounds)
    (2.0, 4.4),   # sepal width, cm
    (1.0, 6.9),   # petal length, cm
    (0.1, 2.5),   # petal width, cm
]
CLASS_NAMES = ["setosa", "versicolor", "virginica"]

# Owner/API settings.
API_HOST = "127.0.0.1"  # local test service only; no public deployment
API_PORT = 8099
N_ESTIMATORS_TEACHER = 200
N_ESTIMATORS_SURROGATE = 200
N_ESTIMATORS_ADAPTIVE = 40
RANDOM_STATE = 42
TRAIN_TEST_SPLIT = 0.80

# Attacker settings.  The full run uses thousands of queries per output mode.
N_QUERIES_RANDOM = 2000
N_QUERIES_ADAPTIVE = 1000
ADAPTIVE_BATCH = 50
EVALUATION_RANDOM_SAMPLES = 5000

# Defense defaults for a real deployment.  The experiment runner temporarily
# uses a larger cap only to measure the attack without 429 responses; the
# standalone API and tests use the normal defense settings.
RATE_LIMIT_PER_MINUTE = 600
ALERT_TOTAL_QUERIES = 1500
ALERT_LOW_DIVERSITY = 0.15
RATE_WINDOW_SECONDS = 60.0
DEMO_RATE_LIMIT_PER_MINUTE = 1_000_000
EXTRACTION_SUCCESS_THRESHOLD = 0.95
