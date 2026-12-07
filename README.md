# JobShield AI - AI-Based Fake Job Detection System

*Intelligent Job Fraud Detection & Analytics Platform*

A Flask web application that estimates whether a job posting is **Likely Genuine** or **Potentially Fake**. Four classifiers (Logistic Regression, Naive Bayes, SVM, Random Forest) are trained on the real Kaggle *Fake Job Postings* dataset (17,880 postings) using NLP preprocessing and TF-IDF features. Results, history and model comparisons are shown in a dashboard UI and stored in SQLite.

## Features
- NLP pipeline: lowercase → tokenization → stop-word removal → Porter stemming → TF-IDF (unigrams + bigrams)
- Four trained and compared models; best model (highest fake-class F1) is the default
- Metrics from real evaluation only: accuracy, precision, recall, F1, confusion matrix (table + charts)
- Prediction confidence, plus transparent rule-based warning signs (fees, WhatsApp/Telegram, free e-mail, ...)
- REST API, input validation, error handling, prediction history, dashboard statistics
- SQLite database with related tables (`jobs`, `predictions`, `models`, `model_evaluations`)
- 88 automated tests (preprocessing, validation, risk, database, API, pages, real trained models)

## Quick start (Windows PowerShell)
```powershell
cd "C:\Users\ANMOLPC\Downloads\AI_Fake_Job_Detection_System\fake_job_detection_system"
.\venv\Scripts\Activate.ps1          # or: python -m venv venv ; .\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python train_model.py                # ~2 minutes; skip if models\*.joblib already exist
python app.py
```
Open <http://127.0.0.1:5000>. Run the tests with `python -m pytest tests -q`.

More detail: [docs/SETUP_GUIDE.md](docs/SETUP_GUIDE.md).

## Pages (premium dark dashboard UI)
| URL | Sidebar section | What it shows |
|---|---|---|
| `/` | Overview | KPIs, detection trend, genuine/fake chart, model summary, recent reports, quick analyze |
| `/detect` | AI Job Scanner | Input form, `.txt` drag-and-drop, staged progress, calls `POST /api/predict` |
| `/reports`, `/result/<id>` | Detection Reports | Report cards; full report with verdict, risk level, indicators, job details |
| `/history` | Prediction History | Searchable, filterable, paginated table |
| `/models` | Model Intelligence | Metric table, charts, confusion matrices, best model, summary |
| `/analytics` | Analytics | Distribution, trend (7/30/90 days), risk levels, usage per model, model insights |
| `/about` | About Project | Overview, problem, objectives, methodology, NLP, TF-IDF, algorithms, stack |

All dashboard/analytics numbers are loaded from the API (`/api/stats`, `/api/models`, `/api/predictions`); nothing is hardcoded.
**Risk level** (Low / Medium / High) is a transparent heuristic: classifier verdict + model score >= 85% + severity of rule-based text indicators. The report page lists the exact points. "Model confidence" is the classifier's probability for its predicted class, not a calibrated fraud probability.

## API
| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/predict` | Analyze a job (JSON). Optional `"model"`: `logistic_regression`, `naive_bayes`, `svm`, `random_forest` |
| GET | `/api/predictions?limit=&offset=&label=fake\|genuine&q=` | Prediction history (`q` searches title/company) |
| GET | `/api/predictions/<id>` | One prediction with full job details |
| GET | `/api/models` | Evaluation metrics of all four models |
| GET | `/api/stats?days=7` | Dashboard statistics (`days` 1-90 for the trend) |
| GET | `/health`, `/api/health` | Health / model availability |

```powershell
$body = @{ title = "Data Entry Clerk"; company = "Easy Jobs"; description = "Earn 500 per day. Pay a registration fee to start. Contact us on WhatsApp." } | ConvertTo-Json
Invoke-RestMethod -Uri http://127.0.0.1:5000/api/predict -Method Post -ContentType "application/json" -Body $body
```

## Project structure
```
app.py                 Flask application factory / entry point
routes.py              HTML pages + JSON API blueprints
config.py              Paths and constants
train_model.py         CLI: train + evaluate all models, save to models/ and the DB
core/
  preprocessing.py     NLP preprocessing
  data.py              Dataset loading and cleaning
  training.py          Model definitions, split, training, saving
  evaluation.py        Metrics, best-model selection, charts
  predictor.py         Model registry (loading + prediction)
  red_flags.py         Rule-based warning signs
  validation.py        Input validation
  services.py          validate → predict → store
  database.py          SQLite schema and queries
templates/ static/     Frontend (HTML, CSS, JS, Chart.js)
data/                  fake_job_postings.csv (Kaggle) and demo_jobs.csv (tiny test set)
models/                *.joblib, metrics.json
tests/                 pytest suite
docs/                  Documentation and diagrams
```

## Documentation
[Project report](docs/PROJECT_REPORT.md) · [System architecture](docs/SYSTEM_ARCHITECTURE.md) · [Database schema](docs/DATABASE_SCHEMA.md) · [Model evaluation](docs/MODEL_EVALUATION.md) · [Setup guide](docs/SETUP_GUIDE.md)

## Limitations
- A text classifier makes mistakes: on the held-out test set the best model still missed ~29% of fake postings (see [MODEL_EVALUATION.md](docs/MODEL_EVALUATION.md)).
- Only the posting text is analysed; the employer, domain and recruiter are not verified.
- "Likely Genuine" is not a guarantee. Never pay a fee to obtain a job.
