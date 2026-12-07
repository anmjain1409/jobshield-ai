"""NLP preprocessing: lowercase -> tokenize -> stop-word removal -> Porter stemming.

The function is stateless (nothing is learned from data), so applying it to the
whole dataset before the train/test split cannot leak information. The learned
part of the feature pipeline (TF-IDF) is fitted on the training split only.
"""
import re
from functools import lru_cache

from nltk.stem import PorterStemmer
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

_STEMMER = PorterStemmer()
_STOP_WORDS = frozenset(ENGLISH_STOP_WORDS)

# The Kaggle dataset masks URLs / e-mails / phones as e.g. "#URL_ab12cd#".
# Real user input contains actual URLs / e-mails. Both map to the same tokens.
_MASKED = re.compile(r"#(url|email|phone)_[a-z0-9]*#", re.IGNORECASE)
_URL = re.compile(r"(https?://|www\.)\S+", re.IGNORECASE)
_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(\.[\w-]+)+\b")
_TOKEN = re.compile(r"[a-z]+")


@lru_cache(maxsize=200_000)
def _stem(word: str) -> str:
    return _STEMMER.stem(word)


def tokenize(text: str) -> list:
    """Lowercase the text and split it into alphabetic tokens."""
    text = text.lower()
    text = _MASKED.sub(lambda m: f" {m.group(1)}token ", text)
    text = _URL.sub(" urltoken ", text)
    text = _EMAIL.sub(" emailtoken ", text)
    return _TOKEN.findall(text)


def preprocess_text(text) -> str:
    """Full pipeline; returns the cleaned, stemmed text as a single string."""
    if text is None or (isinstance(text, float) and text != text):
        return ""
    tokens = tokenize(str(text))
    return " ".join(_stem(t) for t in tokens if len(t) > 1 and t not in _STOP_WORDS)


def combine_fields(title="", company_profile="", description="", requirements="", benefits="") -> str:
    """Join job fields in the same order that was used for training."""
    parts = [title, company_profile, description, requirements, benefits]
    return " ".join(str(p) for p in parts if p)
