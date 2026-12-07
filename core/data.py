"""Dataset loading and cleaning (missing values, duplicates, label validation)."""
import pandas as pd

from config import LABEL_COLUMN, TEXT_COLUMNS
from core.preprocessing import combine_fields, preprocess_text


def load_dataset(path: str):
    """Load a Fake Job Postings style CSV.

    Returns (DataFrame with columns `text` and `label`, cleaning statistics dict).
    """
    raw = pd.read_csv(path)
    if LABEL_COLUMN not in raw.columns:
        raise ValueError(f"CSV must contain a '{LABEL_COLUMN}' column (0 = genuine, 1 = fake).")
    present = [c for c in TEXT_COLUMNS if c in raw.columns]
    if not present:
        raise ValueError("CSV must contain at least one text column: " + ", ".join(TEXT_COLUMNS))

    stats = {"rows_raw": int(len(raw)), "missing_values_filled": int(raw[present].isna().sum().sum())}

    df = raw.copy()
    for c in present:                                            # missing values -> empty text
        df[c] = df[c].fillna("").astype(str)
    df["label"] = pd.to_numeric(df[LABEL_COLUMN], errors="coerce")
    n = len(df)
    df = df[df["label"].isin([0, 1])].copy()
    stats["rows_invalid_label_removed"] = int(n - len(df))
    df["label"] = df["label"].astype(int)

    df["text"] = [combine_fields(*[row.get(c, "") for c in TEXT_COLUMNS])
                  for row in df.to_dict("records")]
    n = len(df)
    df = df[df["text"].str.strip().str.len() > 0]
    stats["rows_empty_text_removed"] = int(n - len(df))

    n = len(df)
    df = df.drop_duplicates(subset=["text"], keep="first")      # exact duplicates / conflicting labels
    stats["duplicates_removed"] = int(n - len(df))

    df = df[["text", "label"]].reset_index(drop=True)
    stats["rows_final"] = int(len(df))
    stats["genuine"] = int((df["label"] == 0).sum())
    stats["fake"] = int((df["label"] == 1).sum())
    if df["label"].nunique() < 2:
        raise ValueError("Dataset must contain both classes (0 and 1).")
    return df, stats


def add_clean_text(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["clean"] = df["text"].map(preprocess_text)
    return df
