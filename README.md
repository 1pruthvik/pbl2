# AI Model Extraction and Protection — Iris Demonstration

This repository is a local, authorized research demonstration of **black-box
model extraction** and a simple **model-protection framework**. It implements
the exact workflow proposed in the project brief:

1. Train an original Random Forest classifier on Iris with an 80:20 split.
2. Expose that teacher only through a local prediction API.
3. Let a simulated attacker generate its own inputs and collect API responses.
4. Train a second Random Forest using only the captured input/output pairs.
5. Compare prediction agreement (fidelity) and true-label accuracy.
6. Analyse API queries for volume, rate, coverage, density, and label entropy.

> **Ethical/scope note:** all queries are made to a student-owned, locally hosted
> Iris model. This is not a deployment against a third-party service. The
> owner/attacker separation is a software simulation, not an operating-system
> security boundary; a real deployment must enforce separate trust domains.

## 1. Preliminary system architecture

```text
TRUSTED MODEL OWNER
+-------------------------------+
| Private Iris training split   |
| RandomForest teacher          |
| teacher_model.joblib          |
+---------------+---------------+
                |
                v
+-------------------------------+       +---------------------------+
| LOCAL PREDICTION API          |       | DEFENSE LAYER             |
| POST /predict                 |       | per-client sliding rate   |
| POST /predict_proba           | -----> | limit + HTTP 429          |
| GET  /health                  |       | volume / coverage alerts  |
+---------------+---------------+       | structured access log     |
                |                       +---------------------------+
                | HTTP responses only
                v
+-------------------------------+
| SIMULATED EXTRACTION CLIENT   |
| public feature schema only    |
| random + adaptive queries     |
| captured input/output CSV     |
+---------------+---------------+
                |
                v
+-------------------------------+
| SURROGATE MODEL               |
| new RandomForest, trained only|
| on captured API pairs         |
+---------------+---------------+
                |
                v
OWNER EVALUATION: prediction agreement + accuracy
OWNER DEFENSE REPORT: query-behaviour analysis
```

The owner-side evaluation and defense report are deliberately separate from the
attacker code. The client does **not** import `train_teacher.py`, load the
teacher joblib file, or read the original Iris labels.

### Protection layers in the proposed framework

- **API gateway:** authenticate clients and apply per-identity/per-network rate
  limits before inference.
- **Output policy:** initially return only the top-1 label; optionally enable
  probabilities to measure confidence leakage.
- **Query monitor:** retain a structured access log and compute behavioural
  features for detection.
- **Response to suspicion:** throttle, challenge, alert, or suspend a client;
  do not rely on a single threshold.
- **Ownership evidence (research extension):** model watermarking or
  fingerprinting can help prove ownership, but is not a substitute for API
  access control and may be removed by a sufficiently motivated attacker.

## 2. Setup

Python 3.10+ is recommended. Use a virtual environment (the sandbox may be
PEP 668 externally managed):

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run the complete experiment:

```bash
python src/run_experiment.py
```

For a smaller smoke test:

```bash
python src/run_experiment.py --quick
```

To compare random-only extraction with the default random + adaptive strategy:

```bash
python src/run_experiment.py --strategy random
```

Run the tests:

```bash
python -m unittest discover -s tests -v
```

The full default run makes **3,000 queries per output mode** (2,000 random plus
1,000 adaptive), for 6,000 API requests in total. It takes a few minutes on a
small laptop. `--quick` uses 600 queries per mode.

## 3. Standalone API and client

Terminal 1 — train and serve the owner model:

```bash
python src/train_teacher.py
python src/api_server.py
```

Terminal 2 — query the API:

```bash
curl -s -X POST http://127.0.0.1:8099/predict \
  -H 'Content-Type: application/json' \
  -d '{"features":[5.1,3.5,1.4,0.2]}'

curl -s -X POST http://127.0.0.1:8099/predict_proba \
  -H 'Content-Type: application/json' \
  -d '{"features":[5.1,3.5,1.4,0.2]}'
```

The feature order is **sepal length, sepal width, petal length, petal width**.
The label-only response has this shape:

```json
{"prediction": 0, "label": "setosa"}
```

The probability response additionally contains:

```json
{"probabilities": [0.91, 0.09, 0.0]}
```

A small authorized client run can then be performed with:

```bash
python src/extraction_client.py label --random 100 --adaptive 0
python src/train_surrogate.py label
```

Use the positional `proba` argument for the confidence-leakage experiment:

```bash
python src/extraction_client.py proba --random 100 --adaptive 0
python src/train_surrogate.py proba
```

The normal standalone API uses the defense default of 600 successful queries
per client per 60 seconds. The full experiment runner raises that cap only as
an experimental control so that both attacks can be measured without 429
responses; it does not change the standalone API default.

## 4. Methodology and threat model

### Owner side

- Dataset: scikit-learn's built-in Iris dataset (150 rows, four numeric
  features, three classes).
- Algorithm: `RandomForestClassifier`, 200 trees, fixed random seed.
- Split: stratified 80:20 train/test split (120 training and 30 test rows).
- The training split and model parameters are treated as private owner assets.
  No original training CSV is created for the attacker.

### Attacker side

- Knows only the public feature names/ranges and HTTP response schema.
- Generates uniform random synthetic inputs, then optionally selects inputs
  about which its current surrogate is least confident (active/adaptive
  querying).
- Sends each input to `/predict` or `/predict_proba`.
- Stores only the returned features and outputs in a capture CSV.
- Trains a new Random Forest from those pairs. For probability mode, a
  multi-output `RandomForestRegressor` learns the soft targets; for label mode,
  a `RandomForestClassifier` learns hard labels.

### Evaluation

For an input `x`, define fidelity/agreement as:

```text
agreement = (1 / N) * sum(1[teacher(x_i) == surrogate(x_i)])
```

The evaluation contains the owner's 30 private Iris test rows plus 5,000
independent uniform synthetic inputs. The report separately gives:

- overall prediction agreement (the main extraction-success metric),
- agreement on the private Iris test rows,
- agreement on random inputs,
- teacher and surrogate accuracy against the true Iris test labels.

**High agreement means functional extraction, not an exact copy of architecture
or parameters.** Accuracy and agreement answer different questions; a surrogate
can occasionally score better on a very small test split while still disagreeing
with the teacher elsewhere.

## 5. Results from the full local run

The full run used 3,000 captured pairs for each surrogate. Results are saved in
`results/comparison.json` and plotted in `results/agreement.png`.

| Experiment | Captured pairs | Overall agreement | Random-input agreement | Iris test agreement | Surrogate test accuracy | Extraction successful (>= 0.95) |
|---|---:|---:|---:|---:|---:|:---:|
| Hard labels only | 3,000 | **0.967992** | 0.968200 | 0.933333 | 0.966667 | Yes |
| Probability vectors | 3,000 | **0.972366** | 0.972600 | 0.933333 | 0.966667 | Yes |

The teacher's private test accuracy in this run was **0.900000** on 30 rows.
The probability-output surrogate had about **0.44 percentage points** higher
overall agreement in this particular run. This is an empirical result for this
small tabular setup, not a universal guarantee; label-only extraction still
successfully replicated the teacher above the chosen threshold.

The defense report (`results/defense_report.json`) recorded 6,000 requests and
raised a volume alert for each attack client after 1,501 successful queries.
The demonstration's high rate cap meant no requests were denied in the attack
log. A separate temporary API run (`results/rate_limit_demo.json`) verifies the
normal limiter: three `200` responses followed by two `429` responses for one
client, while another client remains allowed. Unit and integration tests cover
the same behavior.

## 6. Defense mechanism implemented here

`src/query_monitor.py` and `src/api_server.py` provide:

- a per-client sliding-window rate limit (default 600 queries/minute),
- HTTP 429 responses when the limit is exceeded,
- persistent CSV access logs,
- a successful-query volume threshold (default 1,500) for alerts,
- normalized input-space grid coverage (four bins per feature),
- nearest-neighbour distance as a density signal, and
- label entropy as a broad/targeted probing signal.

These are transparent teaching heuristics, not a claim of production-grade
anomaly detection. See `LITERATURE_SURVEY.md` for related work, defense
comparison, limitations, and research gaps.

## 7. Files and generated artifacts

```text
config.py                         shared paths, schema, and thresholds
src/train_teacher.py              owner-side 80:20 teacher training
src/api_server.py                 local API, rate limiting, access log
src/extraction_client.py          black-box random/adaptive attacker
src/train_surrogate.py            hard-label and soft-label surrogate training
src/compare_models.py             agreement/accuracy evaluation and plot
src/query_monitor.py              defense analytics and log replay
src/defense_demo.py               standalone HTTP 429 demonstration
src/run_experiment.py             end-to-end orchestration
tests/test_core.py                unit and local HTTP integration tests
LITERATURE_SURVEY.md              paper survey and research discussion
```

Generated models, captures, logs, and reports are written to `models/`, `data/`,
and `results/`. They are ignored by Git so large experiment artifacts are not
committed accidentally.

## 8. Interactive dashboard

The repository also includes a React dashboard in `ui/`. It reads the saved
owner-side result files and provides six navigable views: **Overview**, **Attack
lab**, **Comparison**, **Query defense**, **Architecture**, and **Research
notes**. The Attack lab includes an experiment runner and a local prediction
request playground; the Defense view can re-run the HTTP 429 demonstration.

```bash
cd ui
npm install
npm run build
cd ..
python src/dashboard_server.py
```

Open `http://localhost:8100` (the preview server binds to `0.0.0.0`). The
dashboard API is served from the same process, so no CORS configuration or
separate backend is needed. To develop the frontend with hot reloading, run
`npm run dev` inside `ui/`; its Vite proxy forwards `/api` to port 8100.

The dashboard never displays the original training split or model parameters.
Generated dashboard logs and build output are ignored by Git.

## 9. Research extensions

A stronger research project could evaluate distributed query sources, adaptive
attackers that mimic legitimate traffic, privacy-preserving query profiles,
watermark survival after surrogate distillation, and defense false-positive
rates on tabular as well as neural networks.
