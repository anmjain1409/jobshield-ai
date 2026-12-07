"""SQLite persistence: jobs, predictions, models and model evaluation results.

All queries are parameterized. Foreign keys are enforced on every connection.
"""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta

from config import MODEL_FILES
from core.risk import risk_level

SCHEMA = """
CREATE TABLE IF NOT EXISTS models (
    name         TEXT PRIMARY KEY,
    display_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS jobs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT NOT NULL,
    company         TEXT,
    company_profile TEXT,
    description     TEXT NOT NULL,
    requirements    TEXT,
    benefits        TEXT,
    created_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS predictions (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id           INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    model_name       TEXT NOT NULL REFERENCES models(name),
    label            TEXT NOT NULL,
    is_fake          INTEGER NOT NULL CHECK (is_fake IN (0, 1)),
    confidence       REAL NOT NULL,
    fake_probability REAL NOT NULL,
    warnings         TEXT NOT NULL DEFAULT '[]',
    created_at       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS model_evaluations (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    model_name    TEXT NOT NULL REFERENCES models(name),
    trained_at    TEXT NOT NULL,
    accuracy      REAL NOT NULL,
    precision     REAL NOT NULL,
    recall        REAL NOT NULL,
    f1            REAL NOT NULL,
    tn INTEGER NOT NULL, fp INTEGER NOT NULL, fn INTEGER NOT NULL, tp INTEGER NOT NULL,
    train_samples INTEGER NOT NULL,
    test_samples  INTEGER NOT NULL,
    train_seconds REAL,
    is_best       INTEGER NOT NULL DEFAULT 0,
    UNIQUE (model_name, trained_at)
);

CREATE INDEX IF NOT EXISTS idx_predictions_job ON predictions(job_id);
CREATE INDEX IF NOT EXISTS idx_predictions_created ON predictions(created_at);
CREATE INDEX IF NOT EXISTS idx_eval_trained ON model_evaluations(trained_at);
"""


@contextmanager
def connect(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


def init_db(db_path):
    """Create tables (and move an incompatible legacy `predictions` table out of the way)."""
    folder = os.path.dirname(db_path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with connect(db_path) as conn:
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(predictions)")]
        if cols and "job_id" not in cols:
            conn.execute("ALTER TABLE predictions RENAME TO predictions_legacy")
        conn.executescript(SCHEMA)
        conn.executemany("INSERT OR IGNORE INTO models (name, display_name) VALUES (?, ?)",
                         [(k, v[0]) for k, v in MODEL_FILES.items()])


# ---------------------------------------------------------------- jobs / predictions
def save_prediction(db_path, job: dict, result: dict) -> int:
    """Insert the job and its prediction in one transaction; returns the prediction id."""
    ts = now_iso()
    with connect(db_path) as conn:
        cur = conn.execute(
            """INSERT INTO jobs (title, company, company_profile, description, requirements, benefits, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (job["title"], job.get("company", ""), job.get("company_profile", ""), job["description"],
             job.get("requirements", ""), job.get("benefits", ""), ts))
        job_id = cur.lastrowid
        cur = conn.execute(
            """INSERT INTO predictions (job_id, model_name, label, is_fake, confidence, fake_probability, warnings, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (job_id, result["model_name"], result["label"], int(result["is_fake"]), result["confidence"],
             result["fake_probability"], json.dumps(result.get("warnings", [])), ts))
        return cur.lastrowid


_SELECT_PRED = """
SELECT p.id, p.job_id, p.model_name, m.display_name AS model_display, p.label, p.is_fake,
       p.confidence, p.fake_probability, p.warnings, p.created_at,
       j.title, j.company, j.company_profile, j.description, j.requirements, j.benefits
FROM predictions p
JOIN jobs j ON j.id = p.job_id
JOIN models m ON m.name = p.model_name
"""


def _row_to_dict(row):
    d = dict(row)
    d["warnings"] = json.loads(d.get("warnings") or "[]")
    d["is_fake"] = bool(d["is_fake"])
    d["risk"] = risk_level(d["is_fake"], d["fake_probability"], d["warnings"])
    return d


def get_prediction(db_path, prediction_id):
    with connect(db_path) as conn:
        row = conn.execute(_SELECT_PRED + " WHERE p.id = ?", (prediction_id,)).fetchone()
    return _row_to_dict(row) if row else None


def _like(text):
    """Escape LIKE wildcards so user input is matched literally."""
    return "%" + text.replace("!", "!!").replace("%", "!%").replace("_", "!_") + "%"


def list_predictions(db_path, limit=20, offset=0, label=None, q=None):
    """Returns (rows, total). label: None | 'fake' | 'genuine'; q: text searched in title/company."""
    clauses, params = [], []
    if label in ("fake", "genuine"):
        clauses.append("p.is_fake = ?")
        params.append(1 if label == "fake" else 0)
    if q and q.strip():
        clauses.append("(j.title LIKE ? ESCAPE '!' OR j.company LIKE ? ESCAPE '!')")
        params += [_like(q.strip()), _like(q.strip())]
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    with connect(db_path) as conn:
        total = conn.execute("SELECT COUNT(*) FROM predictions p JOIN jobs j ON j.id = p.job_id" + where,
                             params).fetchone()[0]
        rows = conn.execute(_SELECT_PRED + where + " ORDER BY p.id DESC LIMIT ? OFFSET ?",
                            params + [limit, offset]).fetchall()
    return [_row_to_dict(r) for r in rows], total


def get_stats(db_path, days=7) -> dict:
    """Aggregate statistics. `daily` covers the last `days` calendar days (days without data = 0)."""
    since = (date.today() - timedelta(days=days - 1)).isoformat()
    with connect(db_path) as conn:
        row = conn.execute(
            """SELECT COUNT(*) AS total, COALESCE(SUM(is_fake), 0) AS fake,
                      COALESCE(AVG(confidence), 0) AS avg_conf FROM predictions""").fetchone()
        total, fake = row["total"], int(row["fake"])
        by_model = conn.execute(
            """SELECT m.display_name AS model, COUNT(*) AS count, SUM(p.is_fake) AS fake FROM predictions p
               JOIN models m ON m.name = p.model_name GROUP BY p.model_name ORDER BY count DESC""").fetchall()
        daily_rows = conn.execute(
            """SELECT substr(created_at, 1, 10) AS day, COUNT(*) AS total, SUM(is_fake) AS fake
               FROM predictions WHERE substr(created_at, 1, 10) >= ? GROUP BY day""", (since,)).fetchall()
        risk_rows = conn.execute("SELECT is_fake, fake_probability, warnings FROM predictions").fetchall()
        recent = conn.execute(_SELECT_PRED + " ORDER BY p.id DESC LIMIT 5").fetchall()

    by_day = {r["day"]: r for r in daily_rows}
    daily = []
    for i in range(days):
        day = (date.today() - timedelta(days=days - 1 - i)).isoformat()
        r = by_day.get(day)
        daily.append({"day": day, "total": r["total"] if r else 0, "fake": int(r["fake"] or 0) if r else 0})

    risk = {"Low": 0, "Medium": 0, "High": 0}
    for r in risk_rows:
        risk[risk_level(bool(r["is_fake"]), r["fake_probability"], json.loads(r["warnings"] or "[]"))] += 1

    return {
        "total_analyzed": total,
        "genuine": total - fake,
        "fake": fake,
        "fake_percentage": round(100.0 * fake / total, 1) if total else 0.0,
        "genuine_percentage": round(100.0 * (total - fake) / total, 1) if total else 0.0,
        "average_confidence": round(row["avg_conf"], 4),
        "by_model": [{"model": r["model"], "count": r["count"], "fake": int(r["fake"] or 0)} for r in by_model],
        "daily": daily,
        "risk_distribution": risk,
        "recent": [_row_to_dict(r) for r in recent],
    }


# ---------------------------------------------------------------- model evaluations
def save_evaluations(db_path, report: dict) -> None:
    """Store one training run (one row per model) from a report dict (metrics.json format)."""
    with connect(db_path) as conn:
        for key, m in report["models"].items():
            c = m["confusion_matrix"]
            conn.execute(
                """INSERT OR REPLACE INTO model_evaluations
                   (model_name, trained_at, accuracy, precision, recall, f1, tn, fp, fn, tp,
                    train_samples, test_samples, train_seconds, is_best)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (key, report["trained_at"], m["accuracy"], m["precision"], m["recall"], m["f1"],
                 c["tn"], c["fp"], c["fn"], c["tp"], report["train_samples"], report["test_samples"],
                 m.get("train_seconds"), int(key == report["best_model"])))


def latest_evaluations(db_path) -> list:
    with connect(db_path) as conn:
        rows = conn.execute(
            """SELECT e.*, m.display_name FROM model_evaluations e JOIN models m ON m.name = e.model_name
               WHERE e.trained_at = (SELECT MAX(trained_at) FROM model_evaluations)
               ORDER BY e.f1 DESC, e.recall DESC""").fetchall()
    return [dict(r) for r in rows]


def sync_evaluations_from_json(db_path, metrics_path) -> bool:
    """If the DB has no evaluation rows but metrics.json exists, import it."""
    if not os.path.exists(metrics_path):
        return False
    with connect(db_path) as conn:
        n = conn.execute("SELECT COUNT(*) FROM model_evaluations").fetchone()[0]
    if n:
        return False
    with open(metrics_path, encoding="utf-8") as f:
        save_evaluations(db_path, json.load(f))
    return True
