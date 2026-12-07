# System Architecture

## 1. Context diagram
![Context diagram](diagrams/context_diagram.png)

| Entity | Sends to the system | Receives from the system |
|---|---|---|
| Job Seeker (browser) | Job details; requests for history, statistics, model comparison | Verdict (Likely Genuine / Potentially Fake), confidence, warning signs, history, charts |
| Administrator / ML Engineer | Training command, application start | Training log, metrics, confusion matrices |
| Kaggle Fake Job Postings dataset | `fake_job_postings.csv` | – |

Internal stores: SQLite database and four Joblib model files.

## 2. Layers
```
Browser (HTML / CSS / JS / Chart.js)
        │  HTML pages, fetch() → JSON
Flask  (app.py factory, routes.py: `pages` + `api` blueprints)
        │
Service layer (core/services.py)  ← core/validation.py
        │                       │
ModelRegistry (core/predictor.py)  core/red_flags.py     core/database.py → SQLite
        │
models/*.joblib  (TF-IDF + classifier pipelines)

Offline:  train_model.py → core/data.py → core/preprocessing.py → core/training.py → core/evaluation.py
```

## 3. Training workflow (`python train_model.py`)
1. Load CSV; fill missing text with empty strings; drop rows with invalid labels / empty text; drop duplicate texts.
2. Preprocess: lowercase → tokenize → stop-word removal → Porter stemming (stateless, so no leakage).
3. Stratified 80/20 split (`random_state=42`).
4. For each algorithm fit a scikit-learn `Pipeline(TfidfVectorizer → classifier)` **on the training split only** (TF-IDF vocabulary and IDF weights are learned from training data alone).
5. Predict the untouched test split; compute accuracy, precision, recall, F1, confusion matrix.
6. Select the best model by fake-class F1 (ties: recall, precision); save `*.joblib`, `metrics.json`, charts, and DB rows.

## 4. Prediction workflow (`POST /detect` or `POST /api/predict`)
1. `validate_job` – required fields, types, length limits, meaningful description.
2. `ModelRegistry.predict` – combine fields in training order, preprocess, `predict_proba` with the chosen (default: best) model.
3. `find_red_flags` – regex-based warning signs (do not alter the ML verdict).
4. `database.save_prediction` – job + prediction stored in one transaction.
5. Response: label, confidence, fake probability, warnings, link to the result page.

## 5. Design decisions
- **Application factory** (`create_app`) so tests use isolated databases and model directories.
- **Pipeline persistence**: the whole TF-IDF + classifier pipeline is saved, so inference cannot drift from training.
- **SVM probabilities**: `LinearSVC` is wrapped in `CalibratedClassifierCV` to provide `predict_proba` (confidence).
- **Class imbalance (~4.5% fake after cleaning)**: `class_weight="balanced"` for Logistic Regression, SVM and Random Forest; Naive Bayes has no class weights. Accuracy is reported but F1 of the fake class drives model selection.
- **Server-side rendering + JSON API**: pages work without JavaScript; dashboard and model charts load live data from `/api/stats` and `/api/models`.
- **Security basics**: parameterized SQL, Jinja2 auto-escaping, 1 MB request limit, input length limits. There is no authentication; the app is intended for local / demo use.

## 6. API reference
See [README.md](../README.md#api). Errors are JSON: `{"error": "...", "details": {...}}` with status 400 (validation), 404, 405, 413, 503 (no model trained).
