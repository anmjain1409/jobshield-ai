# Project Report – AI-Based Fake Job Detection System

## 1. Introduction
Online recruitment portals make hiring easier but also enable fraudulent postings that charge job seekers fees, harvest personal data or redirect victims to messaging apps. Reviewing every posting manually is impractical. This project builds a machine-learning system that estimates, from the posting text alone, whether a job advertisement is likely genuine or potentially fake, and presents the result through a web application.

## 2. Objectives
1. Build an NLP + ML pipeline that classifies job postings as genuine or fake.
2. Train and compare four algorithms: Logistic Regression, Naive Bayes, SVM, Random Forest.
3. Provide a web interface and REST API for real-time prediction with confidence and warnings.
4. Store prediction history and model evaluation results in a database.
5. Evaluate honestly using accuracy, precision, recall, F1-score and confusion matrices.

## 3. Technology stack
Python 3.11, Flask, scikit-learn, NLTK (Porter stemmer), pandas, Joblib, matplotlib, SQLite, HTML/CSS/JavaScript, Chart.js, pytest.

## 4. Dataset
Kaggle *Real / Fake Job Posting Prediction* (EMSCAD): 17,880 postings, label `fraudulent` (0 genuine, 1 fake). After removing 1,814 duplicate texts, 16,066 postings remain (15,348 genuine, 718 fake). Details: [MODEL_EVALUATION.md](MODEL_EVALUATION.md).

## 5. Methodology
| Stage | Implementation |
|---|---|
| Cleaning | Missing text → empty, duplicate removal, label validation (`core/data.py`) |
| NLP | Lowercase, tokenization, stop-word removal, Porter stemming (`core/preprocessing.py`) |
| Features | TF-IDF, unigrams + bigrams, 20,000 features |
| Leakage control | Duplicates removed before the split; TF-IDF fitted on the training split only (pipeline) |
| Models | LR, Multinomial NB, calibrated Linear SVM, Random Forest (`core/training.py`) |
| Selection | Highest fake-class F1 (ties: recall, precision) |
| Persistence | Joblib pipelines in `models/` |

## 6. Implementation
- **Backend** (`app.py`, `routes.py`, `core/`): application factory, page and API blueprints, validation, model registry, rule-based warning signs, SQLite access layer.
- **Frontend** (`templates/`, `static/`): JobShield AI dark dashboard with collapsible sidebar; Overview, AI Job Scanner, Detection Reports, Prediction History, Model Intelligence, Analytics and About pages; Chart.js charts fed by `/api/stats` and `/api/models`; skeleton loaders, toasts and empty/error states.
- **Database**: `jobs`, `predictions`, `models`, `model_evaluations` with foreign keys ([DATABASE_SCHEMA.md](DATABASE_SCHEMA.md)).
- **Diagrams**: Context diagram and ERD in `docs/diagrams/` ([SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md)).

## 7. Results
| Model | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|
| Logistic Regression | 97.57% | 69.88% | 80.56% | 74.84% |
| Naive Bayes | 97.88% | 86.54% | 62.50% | 72.58% |
| **SVM (best)** | 98.41% | 91.15% | 71.53% | 80.16% |
| Random Forest | 97.48% | 97.01% | 45.14% | 61.61% |

Fake class is the positive class; hold-out test set of 3,214 postings (144 fake). The SVM is selected as the default model. See [MODEL_EVALUATION.md](MODEL_EVALUATION.md) for the confusion matrices and caveats.

## 8. Testing
88 automated tests (`python -m pytest tests -q`):

| Area | What is tested |
|---|---|
| Preprocessing | lowercase/stop-words/stemming, empty and non-text input, URL/e-mail normalisation |
| Dataset | missing values, duplicates, invalid labels, missing label column |
| Validation | empty input, whitespace, missing optional fields, over-long text, wrong types, gibberish |
| Prediction | genuine example, scam example (warning signs), all four models, unknown model, no trained model |
| API | success shapes, 400/404/405/413/503 errors, malformed JSON, history, stats, models |
| Database | insert/retrieve, filtering, statistics, SQL-injection strings, foreign keys, atomic save, legacy migration |
| Pages | all six pages render, form flow, HTML escaping, pagination |
| Real models | all joblib files present; `metrics.json` internally consistent (counts, precision/recall formulas) |

## 9. Limitations and future work
- One random split and no hyper-parameter tuning; use cross-validation and a validation set for stronger evidence.
- Text-only analysis: no employer verification, domain / WHOIS checks or image analysis.
- English-only, 2012–2014 data; periodic retraining on fresh data is needed.
- No user authentication; not hardened for public deployment.
- Possible extensions: transformer-based classifiers (e.g. BERT), explanation of influential words, admin upload of new data, multilingual support.

## 10. Conclusion
The system implements the full workflow – data cleaning, NLP, TF-IDF, four trained classifiers, objective comparison, a Flask API and dashboard, persistent history – and reports its performance honestly: the best model (SVM) reaches 80.2% F1 on the fake class, which is useful as a screening aid but not a replacement for human verification.
