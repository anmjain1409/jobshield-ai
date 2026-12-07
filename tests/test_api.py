import pytest

from conftest import FAKE_JOB, GENUINE_JOB


def post(client, payload, **kw):
    return client.post("/api/predict", json=payload, **kw)


class TestPredictAPI:
    def test_success_shape(self, client):
        r = post(client, GENUINE_JOB)
        assert r.status_code == 201
        d = r.get_json()
        assert d["label"] in ("Likely Genuine", "Potentially Fake")
        assert 0.5 <= d["confidence"] <= 1.0 and 0 <= d["fake_probability"] <= 1
        assert isinstance(d["warnings"], list) and d["id"] > 0

    def test_fake_example_has_warnings(self, client):
        d = post(client, FAKE_JOB).get_json()
        assert any(w["severity"] == "high" for w in d["warnings"])

    @pytest.mark.parametrize("model", ["logistic_regression", "naive_bayes", "svm", "random_forest"])
    def test_every_model_works(self, client, model):
        r = post(client, {**GENUINE_JOB, "model": model})
        assert r.status_code == 201 and r.get_json()["model"] == model

    def test_unknown_model(self, client):
        r = post(client, {**GENUINE_JOB, "model": "gpt"})
        assert r.status_code == 400 and "model" in r.get_json()["details"]

    def test_empty_json_object(self, client):
        r = post(client, {})
        assert r.status_code == 400
        assert {"title", "description"} <= set(r.get_json()["details"])

    def test_missing_description(self, client):
        assert post(client, {"title": "Dev"}).status_code == 400

    def test_not_json(self, client):
        r = client.post("/api/predict", data="title=x", content_type="text/plain")
        assert r.status_code == 400

    def test_malformed_json(self, client):
        r = client.post("/api/predict", data="{bad", content_type="application/json")
        assert r.status_code == 400

    def test_json_array(self, client):
        assert post(client, [1, 2]).status_code == 400

    def test_wrong_types(self, client):
        assert post(client, {"title": 5, "description": ["x"]}).status_code == 400

    def test_long_description_rejected(self, client):
        r = post(client, {"title": "Dev", "description": "engineer " * 3000})
        assert r.status_code == 400

    def test_long_valid_description_accepted(self, client):
        r = post(client, {"title": "Dev", "description": "Build and test software. " * 600})  # ~15k chars
        assert r.status_code == 201

    def test_oversized_body(self, client):
        r = client.post("/api/predict", data="x" * (2 * 1024 * 1024), content_type="application/json")
        assert r.status_code == 413 and "error" in r.get_json()

    def test_no_model_available(self, empty_model_client):
        r = post(empty_model_client, GENUINE_JOB)
        assert r.status_code == 503 and "train_model.py" in r.get_json()["error"]

    def test_get_not_allowed(self, client):
        r = client.get("/api/predict")
        assert r.status_code == 405 and r.get_json()["error"]


class TestReadAPI:
    def test_history_and_detail(self, client):
        pid = post(client, GENUINE_JOB).get_json()["id"]
        lst = client.get("/api/predictions").get_json()
        assert lst["total"] == 1 and lst["items"][0]["id"] == pid
        one = client.get(f"/api/predictions/{pid}").get_json()
        assert one["title"] == GENUINE_JOB["title"]
        assert client.get("/api/predictions/9999").status_code == 404
        assert client.get("/api/predictions?label=bogus").status_code == 400

    def test_stats(self, client):
        post(client, GENUINE_JOB)
        post(client, FAKE_JOB)
        s = client.get("/api/stats").get_json()
        assert s["total_analyzed"] == 2 and s["genuine"] + s["fake"] == 2

    def test_stats_empty(self, client):
        s = client.get("/api/stats").get_json()
        assert s["total_analyzed"] == 0 and s["fake_percentage"] == 0

    def test_models_endpoint(self, client):
        d = client.get("/api/models").get_json()
        assert {m["key"] for m in d["models"]} == {"logistic_regression", "naive_bayes", "svm", "random_forest"}
        assert d["best_model"] in {m["key"] for m in d["models"]}
        for m in d["models"]:
            c = m["confusion_matrix"]
            assert c["tn"] + c["fp"] + c["fn"] + c["tp"] == d["test_samples"]

    def test_models_endpoint_without_training(self, empty_model_client):
        assert empty_model_client.get("/api/models").status_code == 404

    def test_health(self, client):
        assert client.get("/health").get_json()["model_loaded"] is True
        assert client.get("/api/health").status_code == 200

    def test_unknown_api_route_is_json(self, client):
        r = client.get("/api/nope")
        assert r.status_code == 404 and r.get_json()["error"]


class TestPages:
    @pytest.mark.parametrize("path", ["/", "/detect", "/reports", "/history", "/models", "/analytics", "/about"])
    def test_pages_render(self, client, path):
        assert client.get(path).status_code == 200

    def test_form_flow(self, client):
        r = client.post("/detect", data=GENUINE_JOB, follow_redirects=True)
        assert r.status_code == 200 and b"Prediction Result" in r.data
        assert b"Software Engineer" in client.get("/history").data

    def test_form_validation_errors(self, client):
        r = client.post("/detect", data={"title": "", "description": ""})
        assert r.status_code == 200 and b"is required" in r.data

    def test_html_is_escaped(self, client):
        client.post("/detect", data={**GENUINE_JOB, "title": "<script>alert(1)</script>"})
        page = client.get("/history").data
        assert b"<script>alert(1)</script>" not in page and b"&lt;script&gt;" in page

    def test_result_404(self, client):
        assert client.get("/result/12345").status_code == 404

    def test_404_page(self, client):
        assert client.get("/nowhere").status_code == 404

    def test_history_filter_and_pagination(self, client):
        for _ in range(3):
            post(client, GENUINE_JOB)
        assert client.get("/history?page=abc&label=zzz").status_code == 200
        assert client.get("/history?page=999").status_code == 200


class TestRedesignFeatures:
    def test_predict_returns_risk_and_evidence(self, client):
        d = post(client, FAKE_JOB).get_json()
        assert d["risk"] in ("Low", "Medium", "High")
        fee = next(w for w in d["warnings"] if w["code"] == "fee")
        assert "fee" in fee["evidence"].lower()

    def test_genuine_example_is_low_risk_or_not_high(self, client):
        assert post(client, GENUINE_JOB).get_json()["risk"] != "High"

    def test_search_by_title_and_company(self, client):
        post(client, GENUINE_JOB)
        post(client, FAKE_JOB)
        api = lambda q: client.get("/api/predictions", query_string={"q": q}).get_json()
        assert api("software")["total"] == 1
        assert api("GLOBAL easy")["total"] == 1       # case-insensitive, company field
        assert api("zzz-nothing")["total"] == 0
        assert api("")["total"] == 2

    def test_search_treats_wildcards_literally(self, client):
        post(client, GENUINE_JOB)
        assert client.get("/api/predictions", query_string={"q": "%"}).get_json()["total"] == 0
        assert client.get("/api/predictions", query_string={"q": "_"}).get_json()["total"] == 0

    def test_search_on_html_pages(self, client):
        post(client, GENUINE_JOB)
        assert b"Software Engineer" in client.get("/history?q=software").data
        assert b"No matching results" in client.get("/history?q=nothing-like-this").data
        assert b"Software Engineer" in client.get("/reports?q=acme").data

    def test_predictions_have_risk(self, client):
        post(client, FAKE_JOB)
        assert client.get("/api/predictions").get_json()["items"][0]["risk"] in ("Low", "Medium", "High")

    def test_stats_daily_range_and_risk_distribution(self, client):
        post(client, GENUINE_JOB)
        post(client, FAKE_JOB)
        s = client.get("/api/stats?days=14").get_json()
        assert len(s["daily"]) == 14 and sum(d["total"] for d in s["daily"]) == 2
        assert sum(s["risk_distribution"].values()) == 2
        assert sum(m["count"] for m in s["by_model"]) == 2
        assert len(client.get("/api/stats?days=9999").get_json()["daily"]) == 90   # clamped
        assert len(client.get("/api/stats?days=abc").get_json()["daily"]) == 7     # default

    def test_models_api_has_dataset_info(self, client):
        d = client.get("/api/models").get_json()
        assert d["dataset"] and "rows_final" in d["dataset_stats"]

    def test_report_page_content(self, client):
        pid = post(client, FAKE_JOB).get_json()["id"]
        html = client.get(f"/result/{pid}").data
        for needle in (b"Prediction Result", b"Suspicious indicators", b"Model fake score",
                       b"How the risk level is derived", b"Found in text"):
            assert needle in html

    def test_empty_states(self, client):
        assert b"No predictions yet" in client.get("/history").data
        assert b"No predictions yet" in client.get("/reports").data

    def test_sidebar_has_all_sections(self, client):
        html = client.get("/").data
        for label in (b"Overview", b"AI Job Scanner", b"Detection Reports", b"Prediction History",
                      b"Model Intelligence", b"Analytics", b"About Project"):
            assert label in html
