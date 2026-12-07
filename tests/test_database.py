import sqlite3

import pytest

from core import database

JOB = {"title": "Dev", "company": "X", "company_profile": "p", "description": "Build things for users.",
       "requirements": "r", "benefits": "b"}
RESULT = {"model_name": "svm", "label": "Likely Genuine", "is_fake": False, "confidence": 0.9,
          "fake_probability": 0.1, "warnings": [{"code": "x", "severity": "low", "message": "m"}]}


@pytest.fixture()
def db(tmp_path):
    path = str(tmp_path / "t.db")
    database.init_db(path)
    return path


def test_insert_and_retrieve(db):
    pid = database.save_prediction(db, JOB, RESULT)
    p = database.get_prediction(db, pid)
    assert p["title"] == "Dev" and p["label"] == "Likely Genuine" and p["is_fake"] is False
    assert p["warnings"][0]["code"] == "x" and p["model_display"] == "Support Vector Machine"


def test_missing_prediction(db):
    assert database.get_prediction(db, 999) is None


def test_listing_filter_and_stats(db):
    database.save_prediction(db, JOB, RESULT)
    database.save_prediction(db, JOB, {**RESULT, "label": "Potentially Fake", "is_fake": True,
                                       "fake_probability": 0.8, "confidence": 0.8})
    rows, total = database.list_predictions(db, 10, 0, "fake")
    assert total == 1 and rows[0]["is_fake"]
    assert database.list_predictions(db)[1] == 2
    s = database.get_stats(db)
    assert (s["total_analyzed"], s["genuine"], s["fake"]) == (2, 1, 1)
    assert s["fake_percentage"] == 50.0


def test_sql_injection_is_inert(db):
    evil = {**JOB, "title": "x'); DROP TABLE jobs;--"}
    pid = database.save_prediction(db, evil, RESULT)
    assert database.get_prediction(db, pid)["title"] == evil["title"]
    assert database.list_predictions(db, 10, 0, "fake'; DROP TABLE jobs;--")[1] == 1


def test_foreign_keys_enforced(db):
    with pytest.raises(sqlite3.IntegrityError):
        with database.connect(db) as conn:
            conn.execute("INSERT INTO predictions (job_id, model_name, label, is_fake, confidence, "
                         "fake_probability, created_at) VALUES (999, 'svm', 'x', 0, 1, 0, 't')")


def test_atomic_save(db):
    with pytest.raises(sqlite3.IntegrityError):
        database.save_prediction(db, JOB, {**RESULT, "model_name": "not_a_model"})
    assert database.list_predictions(db)[1] == 0
    with database.connect(db) as conn:        # job insert rolled back too
        assert conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 0


def test_legacy_table_migrated(tmp_path):
    path = str(tmp_path / "old.db")
    with sqlite3.connect(path) as c:
        c.execute("CREATE TABLE predictions (id INTEGER PRIMARY KEY, job_title TEXT, description TEXT)")
        c.execute("INSERT INTO predictions (job_title, description) VALUES ('a', 'b')")
    database.init_db(path)
    with database.connect(path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM predictions_legacy").fetchone()[0] == 1
    assert database.save_prediction(path, JOB, RESULT) > 0


def test_evaluations_roundtrip(db):
    report = {"trained_at": "2026-01-01T00:00:00", "train_samples": 80, "test_samples": 20, "best_model": "svm",
              "models": {"svm": {"accuracy": .9, "precision": .8, "recall": .7, "f1": .75, "train_seconds": 1.0,
                                 "confusion_matrix": {"tn": 10, "fp": 1, "fn": 2, "tp": 7}}}}
    database.save_evaluations(db, report)
    rows = database.latest_evaluations(db)
    assert len(rows) == 1 and rows[0]["is_best"] == 1 and rows[0]["tp"] == 7
