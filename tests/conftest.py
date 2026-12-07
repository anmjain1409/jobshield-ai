import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import config  # noqa: E402
from app import create_app  # noqa: E402
from core.data import load_dataset  # noqa: E402
from core.training import train_and_evaluate  # noqa: E402

GENUINE_JOB = {
    "title": "Software Engineer",
    "company": "Acme Technologies",
    "company_profile": "Acme Technologies is a software company with 300 employees building logistics software.",
    "description": ("We are looking for a software engineer to design, build and maintain web services for our "
                    "logistics platform. You will work in an agile team, review code and write automated tests."),
    "requirements": "Bachelor degree in computer science. 3+ years of Python or Java. Experience with SQL.",
    "benefits": "Health insurance, 25 days paid leave, training budget.",
}

FAKE_JOB = {
    "title": "Work From Home Data Entry - Earn $500 Daily",
    "company": "Global Easy Jobs",
    "company_profile": "",
    "description": ("URGENT hiring! No experience needed, no interview. Earn $500 per day from home. Pay a "
                    "refundable registration fee of $99 to receive your starter kit. Contact us on WhatsApp "
                    "or at globaleasyjobs@gmail.com. Limited seats, apply now!"),
    "requirements": "Only a phone and bank account number to receive payments.",
    "benefits": "Guaranteed income, instant joining.",
}


@pytest.fixture(scope="session")
def demo_model_dir(tmp_path_factory):
    """Train all four models on the tiny demo CSV into a temp dir (fast, isolated)."""
    d = tmp_path_factory.mktemp("models")
    df, stats = load_dataset(config.DEMO_DATASET)
    train_and_evaluate(df, str(d), img_dir=None, dataset_stats=stats, dataset_name="demo", progress=lambda *_: None)
    return str(d)


@pytest.fixture()
def app(tmp_path, demo_model_dir):
    return create_app({"TESTING": True, "DB_PATH": str(tmp_path / "test.db"), "MODEL_DIR": demo_model_dir})


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def empty_model_client(tmp_path):
    app = create_app({"TESTING": True, "DB_PATH": str(tmp_path / "t.db"), "MODEL_DIR": str(tmp_path / "nomodels")})
    return app.test_client()
