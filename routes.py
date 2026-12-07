"""HTTP routes: HTML pages (blueprint `pages`) and the JSON API (blueprint `api`, prefix /api)."""
import json
import os

from flask import Blueprint, current_app, flash, jsonify, redirect, render_template, request, url_for

from config import MODEL_FILES
from core import database
from core.predictor import ModelNotAvailable
from core.risk import risk_factors
from core.services import analyze_job
from core.validation import FIELDS, validate_job

pages = Blueprint("pages", __name__)
api = Blueprint("api", __name__, url_prefix="/api")

PER_PAGE = 12


def _db():
    return current_app.config["DB_PATH"]


def _registry():
    return current_app.extensions["registry"]


def _load_metrics_json():
    path = os.path.join(current_app.config["MODEL_DIR"], "metrics.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return None


def _list_args():
    label = request.args.get("label")
    label = label if label in ("fake", "genuine") else None
    q = (request.args.get("q") or "").strip()[:100]
    page = max(request.args.get("page", 1, type=int) or 1, 1)
    return label, q, page


def _model_summary(evaluations):
    """Plain-language facts derived from the stored evaluation rows."""
    if not evaluations:
        return None
    best = next((e for e in evaluations if e["is_best"]), evaluations[0])
    top = lambda key: max(evaluations, key=lambda e: e[key])
    return {"best": best, "top_precision": top("precision"), "top_recall": top("recall"),
            "top_accuracy": top("accuracy"),
            "test_fake": best["tp"] + best["fn"], "test_genuine": best["tn"] + best["fp"]}


# ------------------------------------------------------------------ pages
@pages.route("/")
def dashboard():
    return render_template("index.html")


@pages.route("/detect", methods=["GET", "POST"])
def detect():
    form = {f: "" for f in FIELDS}
    errors = {}
    models = [(k, v[0]) for k, v in MODEL_FILES.items() if k in _registry().available()]
    if request.method == "POST":
        form = {f: request.form.get(f, "") for f in FIELDS}
        clean, errors = validate_job(form)
        model_key = request.form.get("model") or None
        if model_key and model_key not in MODEL_FILES:
            errors["model"] = "Unknown model selected."
        if not errors:
            try:
                result = analyze_job(_registry(), _db(), clean, model_key)
                return redirect(url_for("pages.result", prediction_id=result["id"]))
            except ModelNotAvailable as exc:
                flash(str(exc), "error")
            except Exception:
                current_app.logger.exception("Prediction failed")
                flash("Something went wrong while analysing the job. Please try again.", "error")
        else:
            flash("Please fix the highlighted fields.", "error")
    return render_template("detect.html", form=form, errors=errors, models=models,
                           limits={k: v[1] for k, v in FIELDS.items()})


@pages.route("/result/<int:prediction_id>")
def result(prediction_id):
    pred = database.get_prediction(_db(), prediction_id)
    if pred is None:
        return render_template("error.html", code=404, message="Report not found."), 404
    factors = risk_factors(pred["is_fake"], pred["fake_probability"], pred["warnings"])
    return render_template("result.html", p=pred, risk_factors=factors)


@pages.route("/reports")
def reports():
    label, q, page = _list_args()
    rows, total = database.list_predictions(_db(), PER_PAGE, (page - 1) * PER_PAGE, label, q)
    return render_template("reports.html", rows=rows, total=total, page=page, label=label, q=q,
                           pages_total=max((total + PER_PAGE - 1) // PER_PAGE, 1))


@pages.route("/history")
def history():
    label, q, page = _list_args()
    per_page = 15
    rows, total = database.list_predictions(_db(), per_page, (page - 1) * per_page, label, q)
    return render_template("history.html", rows=rows, total=total, page=page, label=label, q=q,
                           pages_total=max((total + per_page - 1) // per_page, 1))


@pages.route("/models")
def models_page():
    evaluations = database.latest_evaluations(_db())
    return render_template("models.html", evaluations=evaluations, report=_load_metrics_json(),
                           summary=_model_summary(evaluations))


@pages.route("/analytics")
def analytics():
    return render_template("analytics.html")


@pages.route("/about")
def about():
    return render_template("about.html")


# ------------------------------------------------------------------ API
def _error(message, status, **extra):
    return jsonify({"error": message, **extra}), status


@api.route("/predict", methods=["POST"])
def api_predict():
    payload = request.get_json(silent=True)
    if payload is None:
        return _error("Request body must be valid JSON (Content-Type: application/json).", 400)
    clean, errors = validate_job(payload)
    model_key = payload.get("model") if isinstance(payload, dict) else None
    if model_key is not None and model_key not in MODEL_FILES:
        errors["model"] = f"Unknown model. Choose one of: {', '.join(MODEL_FILES)}"
    if errors:
        return _error("Validation failed.", 400, details=errors)
    try:
        r = analyze_job(_registry(), _db(), clean, model_key)
    except ModelNotAvailable as exc:
        return _error(str(exc), 503)
    return jsonify({
        "id": r["id"],
        "label": r["label"],
        "is_fake": r["is_fake"],
        "confidence": r["confidence"],
        "fake_probability": r["fake_probability"],
        "risk": r["risk"],
        "model": r["model_name"],
        "warnings": r["warnings"],
        "result_url": url_for("pages.result", prediction_id=r["id"]),
        "note": "Model output is an estimate, not proof of fraud. Always verify the employer independently.",
    }), 201


@api.route("/predictions")
def api_predictions():
    limit = min(max(request.args.get("limit", 20, type=int) or 20, 1), 100)
    offset = max(request.args.get("offset", 0, type=int) or 0, 0)
    label = request.args.get("label")
    if label not in (None, "", "fake", "genuine"):
        return _error("label must be 'fake' or 'genuine'.", 400)
    q = (request.args.get("q") or "").strip()[:100]
    rows, total = database.list_predictions(_db(), limit, offset, label or None, q or None)
    for r in rows:   # keep list payload small
        r["description"] = r["description"][:300]
        for k in ("company_profile", "requirements", "benefits"):
            r.pop(k, None)
    return jsonify({"total": total, "limit": limit, "offset": offset, "items": rows})


@api.route("/predictions/<int:prediction_id>")
def api_prediction(prediction_id):
    pred = database.get_prediction(_db(), prediction_id)
    if pred is None:
        return _error("Prediction not found.", 404)
    return jsonify(pred)


@api.route("/models")
def api_models():
    evaluations = database.latest_evaluations(_db())
    if not evaluations:
        return _error("No model evaluation found. Run: python train_model.py", 404)
    report = _load_metrics_json() or {}
    return jsonify({
        "trained_at": evaluations[0]["trained_at"],
        "train_samples": evaluations[0]["train_samples"],
        "test_samples": evaluations[0]["test_samples"],
        "selection_metric": report.get("selection_metric"),
        "dataset": report.get("dataset"),
        "dataset_stats": report.get("dataset_stats"),
        "best_model": next((e["model_name"] for e in evaluations if e["is_best"]), None),
        "models": [{
            "key": e["model_name"], "name": e["display_name"], "accuracy": e["accuracy"],
            "precision": e["precision"], "recall": e["recall"], "f1": e["f1"],
            "confusion_matrix": {"tn": e["tn"], "fp": e["fp"], "fn": e["fn"], "tp": e["tp"]},
            "train_seconds": e["train_seconds"], "is_best": bool(e["is_best"]),
        } for e in evaluations],
    })


@api.route("/stats")
def api_stats():
    days = min(max(request.args.get("days", 7, type=int) or 7, 1), 90)
    stats = database.get_stats(_db(), days)
    stats.pop("recent", None)
    return jsonify(stats)


@api.route("/health")
def api_health():
    return health()


def health():
    avail = _registry().available()
    return jsonify({"status": "ok", "models_available": avail, "model_loaded": bool(avail)})
