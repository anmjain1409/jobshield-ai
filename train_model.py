"""Train and evaluate all four models (Logistic Regression, Naive Bayes, SVM, Random Forest).

Usage (PowerShell):
    python train_model.py                      # real Kaggle dataset in data/fake_job_postings.csv
    python train_model.py --data path\\to.csv   # another CSV with a 'fraudulent' column
    python train_model.py --demo               # tiny bundled demo set (workflow check only)

Outputs: models/*.joblib, models/metrics.json, static/img/*.png and the
model_evaluations table of the SQLite database.
"""
import argparse
import os
import sys

import config
from core import database
from core.data import load_dataset
from core.training import train_and_evaluate


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", default=config.KAGGLE_DATASET, help="CSV dataset path")
    parser.add_argument("--demo", action="store_true", help="use the tiny bundled demo dataset")
    parser.add_argument("--model-dir", default=config.MODEL_DIR)
    parser.add_argument("--db", default=config.DB_PATH)
    args = parser.parse_args(argv)

    path = config.DEMO_DATASET if args.demo else args.data
    if not os.path.exists(path):
        print(f"Dataset not found: {path}\nSee SETUP_GUIDE.md ('Dataset') for download instructions.")
        return 1

    print(f"Loading dataset: {path}")
    df, stats = load_dataset(path)
    print("Dataset statistics:", stats)
    if args.demo:
        print("NOTE: demo data is tiny; its metrics only verify that the workflow runs.")

    report = train_and_evaluate(df, args.model_dir, img_dir=config.IMG_DIR, dataset_stats=stats,
                                dataset_name=os.path.basename(path))
    database.init_db(args.db)
    database.save_evaluations(args.db, report)
    print(f"Saved models to {args.model_dir} and evaluation results to {args.db}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
