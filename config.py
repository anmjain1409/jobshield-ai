"""Central configuration (paths and constants) for the Fake Job Detection System."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
MODEL_DIR = os.path.join(BASE_DIR, "models")
IMG_DIR = os.path.join(BASE_DIR, "static", "img")
DB_PATH = os.path.join(BASE_DIR, "predictions.db")

KAGGLE_DATASET = os.path.join(DATA_DIR, "fake_job_postings.csv")
DEMO_DATASET = os.path.join(DATA_DIR, "demo_jobs.csv")

# Text columns of the Kaggle "Fake Job Postings" dataset used for the classifier.
TEXT_COLUMNS = ["title", "company_profile", "description", "requirements", "benefits"]
LABEL_COLUMN = "fraudulent"

# model key -> (display name, joblib filename)
MODEL_FILES = {
    "logistic_regression": ("Logistic Regression", "logistic_regression.joblib"),
    "naive_bayes": ("Naive Bayes", "naive_bayes.joblib"),
    "svm": ("Support Vector Machine", "svm.joblib"),
    "random_forest": ("Random Forest", "random_forest.joblib"),
}

RANDOM_STATE = 42
TEST_SIZE = 0.2
