"""Checks against the models trained on the real Kaggle dataset (skipped if not trained yet)."""
import json
import os

import pytest

import config
from conftest import FAKE_JOB, GENUINE_JOB
from core.predictor import ModelRegistry

METRICS = os.path.join(config.MODEL_DIR, "metrics.json")
pytestmark = pytest.mark.skipif(not os.path.exists(METRICS), reason="run python train_model.py first")


@pytest.fixture(scope="module")
def registry():
    return ModelRegistry(config.MODEL_DIR)


def test_all_model_files_exist(registry):
    assert set(registry.available()) == set(config.MODEL_FILES)


def test_metrics_json_is_consistent():
    report = json.load(open(METRICS, encoding="utf-8"))
    assert report["train_samples"] + report["test_samples"] == report["dataset_stats"]["rows_final"]
    assert report["dataset"] != "demo_jobs.csv", "real models must be trained on the real dataset"
    for m in report["models"].values():
        c = m["confusion_matrix"]
        assert c["tn"] + c["fp"] + c["fn"] + c["tp"] == report["test_samples"]
        assert m["accuracy"] == pytest.approx((c["tn"] + c["tp"]) / report["test_samples"])
        if c["tp"] + c["fp"]:
            assert m["precision"] == pytest.approx(c["tp"] / (c["tp"] + c["fp"]))
        assert m["recall"] == pytest.approx(c["tp"] / (c["tp"] + c["fn"]))
    best = max(report["models"], key=lambda k: report["models"][k]["f1"])
    assert report["best_model"] == best


@pytest.mark.parametrize("key", list(config.MODEL_FILES))
def test_probabilities_valid(registry, key):
    for job in (GENUINE_JOB, FAKE_JOB):
        r = registry.predict(job, key)
        assert 0 <= r["fake_probability"] <= 1 and 0.5 <= r["confidence"] <= 1


def test_best_model_separates_examples(registry):
    g, f = registry.predict(GENUINE_JOB), registry.predict(FAKE_JOB)
    assert f["fake_probability"] > g["fake_probability"]
