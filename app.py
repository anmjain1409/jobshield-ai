"""Flask application factory and entry point.

Run:  python app.py        (development server on http://127.0.0.1:5000)
"""
import os

from flask import Flask, jsonify, render_template, request

import config
from core import database
from core.predictor import ModelRegistry


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
        DB_PATH=config.DB_PATH,
        MODEL_DIR=config.MODEL_DIR,
        MAX_CONTENT_LENGTH=1024 * 1024,   # 1 MB request limit
    )
    if test_config:
        app.config.update(test_config)

    database.init_db(app.config["DB_PATH"])
    database.sync_evaluations_from_json(app.config["DB_PATH"],
                                        os.path.join(app.config["MODEL_DIR"], "metrics.json"))
    app.extensions["registry"] = ModelRegistry(app.config["MODEL_DIR"])

    import routes
    app.register_blueprint(routes.pages)
    app.register_blueprint(routes.api)
    app.add_url_rule("/health", "health", routes.health)

    @app.template_filter("pct")
    def pct(value, digits=1):
        try:
            return f"{float(value) * 100:.{digits}f}%"
        except (TypeError, ValueError):
            return "-"

    def wants_json():
        return request.path.startswith("/api/")

    @app.errorhandler(404)
    def not_found(_):
        if wants_json():
            return jsonify({"error": "Not found."}), 404
        return render_template("error.html", code=404, message="Page not found."), 404

    @app.errorhandler(405)
    def not_allowed(_):
        if wants_json():
            return jsonify({"error": "Method not allowed."}), 405
        return render_template("error.html", code=405, message="Method not allowed."), 405

    @app.errorhandler(413)
    def too_large(_):
        if wants_json():
            return jsonify({"error": "Request too large (max 1 MB)."}), 413
        return render_template("error.html", code=413, message="Submitted data is too large."), 413

    @app.errorhandler(500)
    def server_error(_):
        if wants_json():
            return jsonify({"error": "Internal server error."}), 500
        return render_template("error.html", code=500, message="Internal server error."), 500

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug=os.environ.get("FLASK_DEBUG") == "1")
