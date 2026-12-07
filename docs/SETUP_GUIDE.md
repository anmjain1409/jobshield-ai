# Setup Guide (Windows PowerShell)

## 1. Prerequisites
- Python 3.10 or newer (tested with 3.11)
- Internet access for `pip install` (and for the dataset if you do not already have it)

## 2. Install
```powershell
cd "C:\Users\ANMOLPC\Downloads\AI_Fake_Job_Detection_System\fake_job_detection_system"
.\venv\Scripts\Activate.ps1
# If activation is blocked:  Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
pip install -r requirements.txt
```
No new virtual environment is needed; the existing `venv` is reused. To start fresh instead: `python -m venv .venv ; .\.venv\Scripts\Activate.ps1`.

NLTK is used only for the Porter stemmer, which needs no extra downloads.

## 3. Dataset
The project uses the Kaggle dataset **"Real / Fake Job Posting Prediction"** (EMSCAD, 17,880 rows, 866 fraudulent). Required file: `data\fake_job_postings.csv` (already present in this project).

If you need to get it again, either:
1. Kaggle: <https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction> → Download → extract `fake_job_postings.csv` into `data\`.
2. Mirror (no login), PowerShell:
   ```powershell
   Invoke-WebRequest "https://huggingface.co/datasets/victor/real-or-fake-fake-jobposting-prediction/resolve/main/fake_job_postings.csv" -OutFile data\fake_job_postings.csv
   ```

The CSV must contain the `fraudulent` column (0 = genuine, 1 = fake) and any of `title, company_profile, description, requirements, benefits`.

## 4. Train the models
```powershell
python train_model.py
```
Takes about two minutes. Creates:
- `models\logistic_regression.joblib`, `naive_bayes.joblib`, `svm.joblib`, `random_forest.joblib`
- `models\metrics.json` (all metrics and the best model)
- `static\img\model_comparison.png`, `static\img\confusion_matrices.png`
- rows in the `model_evaluations` table of `predictions.db`

Options: `--data <csv>` (another dataset), `--demo` (30-row demo set; only checks that the workflow runs, **metrics are not meaningful**).

## 5. Run the application
```powershell
python app.py
```
Open <http://127.0.0.1:5000>. Stop with Ctrl+C. Set `$env:FLASK_DEBUG = "1"` for auto-reload while developing, and `$env:SECRET_KEY = "<random string>"` outside local use.

## 6. Run the tests
```powershell
python -m pytest tests -q
```
`tests\test_real_models.py` uses the trained models and is skipped automatically if you have not trained yet.

## 7. Regenerate diagrams
```powershell
python docs\generate_diagrams.py
```
The ERD is generated from the real schema in `core\database.py`.

## 8. Troubleshooting
| Problem | Fix |
|---|---|
| "No trained model found" banner | Run `python train_model.py`, then restart the app |
| `ModuleNotFoundError` | Activate the venv and run `pip install -r requirements.txt` |
| Port 5000 already in use | Change the port in the last line of `app.py` |
| Old history is missing | A legacy `predictions` table (old schema) is renamed to `predictions_legacy` automatically; nothing is deleted |
| Models trained with a different scikit-learn version fail to load | Re-run `python train_model.py` |
