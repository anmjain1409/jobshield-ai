"""Model evaluation: metrics, confusion matrix, comparison charts. Nothing is hardcoded."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score

METRIC_KEYS = ["accuracy", "precision", "recall", "f1"]


def compute_metrics(y_true, y_pred) -> dict:
    """Metrics for the positive class (1 = fake job) plus the confusion matrix."""
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, pos_label=1, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, pos_label=1, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, pos_label=1, zero_division=0)),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def select_best(results: dict) -> str:
    """Best model = highest F1 on the fake class (accuracy is misleading on imbalanced
    data); ties are broken by recall, then precision."""
    return max(results, key=lambda k: (results[k]["f1"], results[k]["recall"], results[k]["precision"]))


def plot_comparison(results: dict, names: dict, path: str) -> None:
    keys = list(results)
    x = np.arange(len(keys))
    width = 0.2
    fig, ax = plt.subplots(figsize=(9, 5))
    for i, m in enumerate(METRIC_KEYS):
        vals = [results[k][m] for k in keys]
        bars = ax.bar(x + (i - 1.5) * width, vals, width, label="F1-score" if m == "f1" else m.capitalize())
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.01, f"{v:.2f}", ha="center", fontsize=7)
    ax.set_xticks(x)
    ax.set_xticklabels([names[k] for k in keys], fontsize=9)
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("Score (fake class)")
    ax.set_title("Model performance comparison (hold-out test set)")
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.1), frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def plot_confusion_matrices(results: dict, names: dict, path: str) -> None:
    keys = list(results)
    fig, axes = plt.subplots(1, len(keys), figsize=(4 * len(keys), 4))
    axes = np.atleast_1d(axes)
    for ax, k in zip(axes, keys):
        c = results[k]["confusion_matrix"]
        mat = np.array([[c["tn"], c["fp"]], [c["fn"], c["tp"]]])
        ax.imshow(mat, cmap="Blues")
        for (i, j), v in np.ndenumerate(mat):
            ax.text(j, i, str(v), ha="center", va="center",
                    color="white" if v > mat.max() / 2 else "black", fontsize=13)
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xticklabels(["Genuine", "Fake"])
        ax.set_yticklabels(["Genuine", "Fake"])
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
        ax.set_title(names[k], fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def make_charts(results: dict, names: dict, img_dir: str) -> None:
    os.makedirs(img_dir, exist_ok=True)
    plot_comparison(results, names, os.path.join(img_dir, "model_comparison.png"))
    plot_confusion_matrices(results, names, os.path.join(img_dir, "confusion_matrices.png"))
