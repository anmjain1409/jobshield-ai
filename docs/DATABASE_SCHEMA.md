# Database Schema

SQLite file: `predictions.db` (created automatically by `core/database.py: init_db`). Foreign keys are enabled on every connection (`PRAGMA foreign_keys = ON`); all queries are parameterized.

ERD (generated from the implemented schema by `docs/generate_diagrams.py`): ![ERD](diagrams/erd.png)

```mermaid
erDiagram
    JOBS ||--o{ PREDICTIONS : "has"
    MODELS ||--o{ PREDICTIONS : "classifies"
    MODELS ||--o{ MODEL_EVALUATIONS : "evaluated in"
```

## Tables

### `models` (reference data, seeded with the four algorithms)
| Column | Type | Notes |
|---|---|---|
| name | TEXT PK | `logistic_regression`, `naive_bayes`, `svm`, `random_forest` |
| display_name | TEXT NOT NULL | e.g. "Support Vector Machine" |

### `jobs` (submitted job postings)
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK AUTOINCREMENT | |
| title | TEXT NOT NULL | |
| company, company_profile, requirements, benefits | TEXT | optional |
| description | TEXT NOT NULL | |
| created_at | TEXT NOT NULL | ISO timestamp |

### `predictions`
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK AUTOINCREMENT | |
| job_id | INTEGER NOT NULL | FK → `jobs.id`, `ON DELETE CASCADE` |
| model_name | TEXT NOT NULL | FK → `models.name` |
| label | TEXT NOT NULL | "Likely Genuine" / "Potentially Fake" |
| is_fake | INTEGER NOT NULL | CHECK 0/1 |
| confidence | REAL NOT NULL | probability of the predicted class |
| fake_probability | REAL NOT NULL | probability that the posting is fake |
| warnings | TEXT NOT NULL | JSON list of rule-based warning signs |
| created_at | TEXT NOT NULL | |

Indexes: `idx_predictions_job(job_id)`, `idx_predictions_created(created_at)`.

### `model_evaluations` (one row per model per training run)
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK AUTOINCREMENT | |
| model_name | TEXT NOT NULL | FK → `models.name` |
| trained_at | TEXT NOT NULL | UNIQUE together with `model_name` |
| accuracy, precision, recall, f1 | REAL NOT NULL | fake class is the positive class |
| tn, fp, fn, tp | INTEGER NOT NULL | confusion matrix |
| train_samples, test_samples | INTEGER NOT NULL | |
| train_seconds | REAL | |
| is_best | INTEGER NOT NULL | 1 for the selected best model of that run |

The web app shows the run with the latest `trained_at`.

## Relationships
- One **job** has many **predictions** (a job could be re-analyzed with another model); deleting a job deletes its predictions.
- One **model** classifies many **predictions** and has many **evaluation** rows (one per training run).

## Transaction behaviour
`save_prediction` inserts the job and its prediction in one transaction; if the second insert fails (for example an unknown model), the job insert is rolled back (covered by `tests/test_database.py::test_atomic_save`).

## Legacy data
Older versions stored predictions in a flat `predictions` table (`job_title, company, description, prediction, confidence, created_at`). On start-up such a table is renamed to `predictions_legacy`; its rows are preserved but not displayed.
