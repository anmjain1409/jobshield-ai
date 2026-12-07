# Model Evaluation

All numbers below were produced by `python train_model.py` on 2026-12-06 and are read from `models/metrics.json` (they are not hand-entered). Re-training regenerates the file, the charts and the database rows; re-run the command and copy the table again if you retrain.

## Dataset
Kaggle *Real / Fake Job Posting Prediction* (EMSCAD): `data/fake_job_postings.csv`.

| Step | Rows |
|---|---|
| Raw rows | 17,880 |
| Missing text cells filled with empty text | 13,217 cells |
| Invalid labels / empty text removed | 0 / 0 |
| Duplicate postings removed (identical text) | 1,814 |
| **Rows used** | **16,066** (15,348 genuine, 718 fake = 4.5%) |
| Training split (80%) | 12,852 |
| Test split (20%, stratified) | 3,214 (3,070 genuine, 144 fake) |

Duplicates were removed **before** splitting so that the same posting cannot appear in both train and test.

## Method
- Text = title + company profile + description + requirements + benefits.
- Preprocessing: lowercase, regex tokenization, English stop-word removal (scikit-learn list), Porter stemming; URLs / e-mails / phone placeholders mapped to tokens.
- TF-IDF (unigrams + bigrams, `max_features=20000`, `min_df=2`, sublinear TF) fitted **only on the training split** (inside the scikit-learn `Pipeline`).
- Models: Logistic Regression (`liblinear`, balanced weights), Multinomial Naive Bayes (`alpha=0.1`), Linear SVM with probability calibration (balanced weights), Random Forest (200 trees, balanced-subsample weights). Random seed 42.
- Metrics treat **fake = positive class**.

## Results (hold-out test set)
| Model | Accuracy | Precision | Recall | F1 | TN | FP | FN | TP |
|---|---|---|---|---|---|---|---|---|
| Logistic Regression | 97.57% | 69.88% | 80.56% | 74.84% | 3020 | 50 | 28 | 116 |
| Naive Bayes | 97.88% | 86.54% | 62.50% | 72.58% | 3056 | 14 | 54 | 90 |
| **Support Vector Machine** | **98.41%** | 91.15% | 71.53% | **80.16%** | 3060 | 10 | 41 | 103 |
| Random Forest | 97.48% | 97.01% | 45.14% | 61.61% | 3068 | 2 | 79 | 65 |

Charts: `static/img/model_comparison.png`, `static/img/confusion_matrices.png` (also shown interactively on the **Model Performance** page).

![Comparison](../static/img/model_comparison.png)
![Confusion matrices](../static/img/confusion_matrices.png)

## Interpretation
- **Best model: Support Vector Machine** – highest F1 on the fake class (selection rule: F1, then recall, then precision).
- Accuracy is ≥97% for every model, but a model that predicted "genuine" for everything would already score 95.5%. Precision, recall and F1 of the fake class are therefore the meaningful numbers.
- Logistic Regression has the best recall (finds the most fake postings) at the cost of more false alarms (50). Random Forest is very precise (only 2 false alarms) but misses more than half of fake postings.
- The chosen SVM still misses 41 of 144 fake postings (28.5%) and wrongly flags 10 genuine ones.

## Caveats (please state these honestly in the viva / report)
1. **Single split.** Results come from one stratified 80/20 split; with only 144 fake test postings, differences of a few points between models are within noise. Cross-validation would give more stable estimates.
2. **Selection on the test set.** The best model was picked using the same test set that is reported, so its score is mildly optimistic. A separate validation split or nested cross-validation would remove this bias.
3. **No hyper-parameter tuning** was done; defaults and sensible settings were used.
4. **Dataset age and domain.** EMSCAD postings are from 2012–2014 and mostly English-language; scam styles change.
5. Duplicate removal lowered the fake count from 866 to 718; scores on the raw (duplicate-containing) data would look higher because of train/test overlap.

## Reproduce
```powershell
python train_model.py
python -m pytest tests\test_real_models.py -q   # checks metrics.json is internally consistent
```
