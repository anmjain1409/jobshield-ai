import pandas as pd
import pytest

from conftest import FAKE_JOB, GENUINE_JOB
from core.data import load_dataset
from core.preprocessing import preprocess_text
from core.red_flags import find_red_flags
from core.validation import validate_job


class TestPreprocessing:
    def test_lowercase_stopwords_stemming(self):
        out = preprocess_text("The Developers ARE Building Applications")
        assert out == "develop build applic"

    def test_non_text_inputs(self):
        assert preprocess_text(None) == ""
        assert preprocess_text(float("nan")) == ""
        assert preprocess_text("") == ""
        assert preprocess_text("!!! 123 ???") == ""

    def test_urls_and_emails_are_normalised(self):
        assert "urltoken" in preprocess_text("Visit https://scam.example.com now")
        assert "emailtoken" in preprocess_text("mail me at a.b@gmail.com")
        assert "urltoken" in preprocess_text("see #URL_1a2b3c# for details")


class TestValidation:
    def test_valid(self):
        clean, errors = validate_job(GENUINE_JOB)
        assert errors == {} and clean["title"] == "Software Engineer"

    def test_empty_input(self):
        _, errors = validate_job({})
        assert "title" in errors and "description" in errors

    def test_whitespace_only(self):
        _, errors = validate_job({"title": "   ", "description": "\n\t "})
        assert "title" in errors and "description" in errors

    def test_missing_optional_fields_ok(self):
        _, errors = validate_job({"title": "Cook", "description": "Prepare food for our restaurant guests."})
        assert errors == {}

    def test_too_long(self):
        _, errors = validate_job({"title": "x", "description": "word " * 5000})
        assert "description" in errors

    @pytest.mark.parametrize("bad", [123, ["a"], {"a": 1}, True])
    def test_non_string_values(self, bad):
        _, errors = validate_job({"title": bad, "description": "A proper description of the job here."})
        assert "title" in errors

    def test_gibberish_description(self):
        _, errors = validate_job({"title": "Job", "description": "!!!!!!!!!!!!!!!!!!!!!!!!!!!"})
        assert "description" in errors

    def test_non_object_payload(self):
        assert validate_job(["x"])[1]
        assert validate_job("x")[1]

    def test_control_chars_stripped(self):
        clean, _ = validate_job({"title": "Dev\x00", "description": "Build software for customers daily."})
        assert clean["title"] == "Dev"


class TestRedFlags:
    def test_fake_job_flags(self):
        codes = {f["code"] for f in find_red_flags(FAKE_JOB)}
        assert {"fee", "messaging", "free_email", "no_experience", "urgency"} <= codes

    def test_genuine_job_has_no_high_flags(self):
        assert not [f for f in find_red_flags(GENUINE_JOB) if f["severity"] == "high"]


class TestDataset:
    def test_cleaning(self, tmp_path):
        p = tmp_path / "d.csv"
        pd.DataFrame({
            "title": ["A", "A", None, "B", "C"],
            "description": ["same text", "same text", None, "other text here", "more text"],
            "fraudulent": [0, 0, 1, 1, 7],
        }).to_csv(p, index=False)
        df, stats = load_dataset(str(p))
        assert stats["duplicates_removed"] == 1
        assert stats["rows_invalid_label_removed"] == 1     # label 7
        assert stats["rows_empty_text_removed"] == 1        # all-missing row
        assert len(df) == 2

    def test_missing_label_column(self, tmp_path):
        p = tmp_path / "d.csv"
        pd.DataFrame({"title": ["a"], "description": ["b"]}).to_csv(p, index=False)
        with pytest.raises(ValueError):
            load_dataset(str(p))
