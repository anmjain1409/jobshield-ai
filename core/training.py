"""Train, evaluate and persist the four classifiers required by the synopsis."""
import json
import os
import time
from datetime import datetime

import joblib
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from config import MODEL_FILES, RANDOM_STATE, TEST_SIZE
from core.data import add_clean_text
from core.evaluation import compute_metrics, make_charts, select_best


def build_classifiers() -> dict:
    return {
        "logistic_regression": LogisticRegression(max_iter=1000, class_weight="balanced",
                                                  solver="liblinear", random_state=RANDOM_STATE),
        "naive_bayes": MultinomialNB(alpha=0.1),
        # LinearSVC has no probabilities; calibration gives predict_proba for confidence.
        "svm": CalibratedClassifierCV(LinearSVC(class_weight="balanced", random_state=RANDOM_STATE), cv=3),
        "random_forest": RandomForestClassifier(n_estimators=200, class_weight="balanced_subsample",
                                                n_jobs=-1, random_state=RANDOM_STATE),
    }


def build_pipeline(classifier) -> Pipeline:
    # TF-IDF lives inside the pipeline so it is fitted on the training split only.
    tfidf = TfidfVectorizer(max_features=20000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    return Pipeline([("tfidf", tfidf), ("clf", classifier)])


def train_and_evaluate(df, model_dir, img_dir=None, dataset_stats=None, dataset_name="", progress=print):
    """Train all models on an 80% split, evaluate on the untouched 20%, save everything.

    df: DataFrame with `text` and `label` (see core.data.load_dataset).
    Returns the report dict that is also written to <model_dir>/metrics.json.
    """
    os.makedirs(model_dir, exist_ok=True)
    progress("Preprocessing text (lowercase, tokenize, stop-words, stemming)...")
    t0 = time.time()
    df = add_clean_text(df)
    progress(f"  done in {time.time() - t0:.1f}s")

    min_class = df["label"].value_counts().min()
    X_train, X_test, y_train, y_test = train_test_split(
        df["clean"], df["label"], test_size=TEST_SIZE, random_state=RANDOM_STATE,
        stratify=df["label"] if min_class >= 2 else None)

    results, names = {}, {k: v[0] for k, v in MODEL_FILES.items()}
    for key, clf in build_classifiers().items():
        progress(f"Training {names[key]}...")
        t0 = time.time()
        pipe = build_pipeline(clf)
        pipe.fit(X_train, y_train)
        seconds = time.time() - t0
        metrics = compute_metrics(y_test, pipe.predict(X_test))
        metrics["train_seconds"] = round(seconds, 2)
        results[key] = metrics
        path = os.path.join(model_dir, MODEL_FILES[key][1])
        joblib.dump(pipe, path, compress=3)
        metrics["file_mb"] = round(os.path.getsize(path) / 1e6, 2)
        progress(f"  F1={metrics['f1']:.4f} precision={metrics['precision']:.4f} "
                 f"recall={metrics['recall']:.4f} accuracy={metrics['accuracy']:.4f} ({seconds:.1f}s)")

    best = select_best(results)
    report = {
        "trained_at": datetime.now().isoformat(timespec="seconds"),
        "dataset": dataset_name,
        "dataset_stats": dataset_stats or {},
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "test_fake": int((y_test == 1).sum()),
        "test_genuine": int((y_test == 0).sum()),
        "selection_metric": "F1-score of the fake class (ties: recall, precision)",
        "best_model": best,
        "models": {k: {"display_name": names[k], **v} for k, v in results.items()},
    }
    with open(os.path.join(model_dir, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    if img_dir:
        make_charts(results, names, img_dir)
    progress(f"Best model: {names[best]}")
    return report
