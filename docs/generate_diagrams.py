"""Generate docs/diagrams/context_diagram.png and docs/diagrams/erd.png.

The ERD is built by reading the real SQLite schema (core.database.SCHEMA), so it
always matches the implemented database.   Run:  python docs/generate_diagrams.py
"""
import os
import sqlite3
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from core import database  # noqa: E402

OUT = os.path.join(ROOT, "docs", "diagrams")
os.makedirs(OUT, exist_ok=True)


def arrow(ax, p1, p2, label, label_xy, color="#37474f", rad=0.0, ha="center"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=14, lw=1.4, color=color,
                                 connectionstyle=f"arc3,rad={rad}", zorder=2))
    ax.text(*label_xy, label, fontsize=8.5, ha=ha, va="center", color=color,
            bbox=dict(fc="white", ec="none", pad=1.5), zorder=3)


def context_diagram():
    fig, ax = plt.subplots(figsize=(13, 7.5))
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 7.5)
    ax.axis("off")
    ax.set_title("Context Diagram (Level 0) - AI-Based Fake Job Detection System", fontsize=14, weight="bold")

    ax.add_patch(plt.Circle((6.5, 3.75), 1.75, fc="#e8eaf6", ec="#3949ab", lw=2.5, zorder=1))
    ax.text(6.5, 3.75, "AI-Based\nFake Job Detection\nSystem\n(Flask + ML + SQLite)", ha="center", va="center",
            fontsize=11, weight="bold", color="#283593", zorder=3)

    def entity(x, y, w, h, text, color):
        ax.add_patch(Rectangle((x, y), w, h, fc=color, ec="#455a64", lw=2, zorder=1))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=11, weight="bold", zorder=3)

    entity(0.3, 2.95, 2.6, 1.6, "Job Seeker\n(User, via web browser)", "#e0f2f1")
    entity(10.1, 5.4, 2.6, 1.5, "Administrator /\nML Engineer", "#fff3e0")
    entity(10.1, 0.5, 2.6, 1.5, "Kaggle Fake Job\nPostings Dataset", "#fce4ec")
    # Job seeker (via the web browser UI)
    arrow(ax, (2.9, 4.25), (4.85, 4.5), "Job details (title, company, profile,\ndescription, requirements, benefits)", (3.5, 5.2))
    arrow(ax, (4.85, 3.0), (2.9, 3.25), "Prediction (Likely Genuine / Potentially\nFake), confidence, warning signs", (3.4, 2.4))
    arrow(ax, (2.9, 3.6), (4.7, 3.65), "", (3.8, 3.65))
    ax.text(3.75, 3.95, "Requests: history, stats,\nmodel comparison", fontsize=7.5, ha="center", color="#37474f")
    # Admin
    arrow(ax, (10.1, 6.0), (7.9, 5.1), "Run training command,\nstart application", (9.4, 6.3))
    arrow(ax, (7.95, 4.7), (10.1, 5.75), "Training log, accuracy / precision /\nrecall / F1, confusion matrices", (9.65, 4.85), rad=0.0)
    # Dataset
    arrow(ax, (10.1, 1.25), (7.8, 2.6), "fake_job_postings.csv\n(text + 'fraudulent' label)", (9.5, 2.35))

    ax.text(5.0, 0.35, "Internal data stores: SQLite (jobs, predictions, models, model_evaluations)  |  Joblib model files (4 trained pipelines)",
            ha="center", fontsize=9, style="italic", color="#455a64")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "context_diagram.png"), dpi=140)
    plt.close(fig)


def read_schema():
    """Tables -> list of (column, type, flags) read from a freshly created SQLite DB."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(database.SCHEMA)
    tables = {}
    for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
        fks = {r[3]: f"{r[2]}.{r[4]}" for r in conn.execute(f"PRAGMA foreign_key_list({name})")}
        cols = []
        for _, col, typ, notnull, _, pk in conn.execute(f"PRAGMA table_info({name})"):
            flags = ("PK " if pk else "") + ("FK " if col in fks else "")
            cols.append((col, typ, flags.strip()))
        tables[name] = cols
    return tables


def erd():
    tables = read_schema()
    pos = {"jobs": (0.4, 1.9), "predictions": (5.6, 1.2), "models": (10.6, 3.1), "model_evaluations": (10.6, 6.0)}
    width = 4.1
    row_h = 0.42
    fig, ax = plt.subplots(figsize=(15, 13.5))
    ax.set_xlim(0, 15)
    ax.set_ylim(0, 13.6)
    ax.axis("off")
    fig.suptitle("Entity Relationship Diagram - SQLite database (generated from the implemented schema)",
                 fontsize=14, weight="bold", y=0.985)

    boxes = {}
    for name, (x, y) in pos.items():
        cols = tables[name]
        h = row_h * (len(cols) + 1)
        top = y + h
        ax.add_patch(Rectangle((x, y), width, h, fc="white", ec="#37474f", lw=2, zorder=2))
        ax.add_patch(Rectangle((x, top - row_h), width, row_h, fc="#3949ab", ec="#37474f", lw=2, zorder=3))
        ax.text(x + width / 2, top - row_h / 2, name.upper(), color="white", weight="bold", ha="center",
                va="center", fontsize=11, zorder=4)
        for i, (col, typ, flags) in enumerate(cols):
            cy = top - row_h * (i + 1.5)
            if flags:
                ax.text(x + 0.12, cy, flags, fontsize=8.5, weight="bold", va="center",
                        color="#c62828" if "PK" in flags else "#ef6c00", zorder=4)
            ax.text(x + 0.85, cy, col, fontsize=9, va="center", zorder=4)
            ax.text(x + width - 0.1, cy, typ, fontsize=8, va="center", ha="right", color="#607d8b", zorder=4)
        boxes[name] = (x, y, width, h)

    def edge(a, b, side_a, side_b, la, lb):
        def pt(box, side):
            x, y, w, h = boxes[box]
            return {"r": (x + w, y + h / 2), "l": (x, y + h / 2), "t": (x + w / 2, y + h), "b": (x + w / 2, y)}[side]
        p1, p2 = pt(a, side_a), pt(b, side_b)
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color="#37474f", lw=1.8, zorder=1)
        ax.text(p1[0] + (0.25 if side_a == "r" else -0.25), p1[1] + 0.3, la, fontsize=12, weight="bold", color="#c62828")
        ax.text(p2[0] + (0.25 if side_b == "r" else -0.25 if side_b == "l" else 0), p2[1] + 0.3, lb,
                fontsize=12, weight="bold", color="#c62828")

    # jobs 1 ---- N predictions
    edge("jobs", "predictions", "r", "l", "1", "N")
    # models 1 ---- N predictions
    edge("models", "predictions", "l", "r", "1", "N")
    # models 1 ---- N model_evaluations
    edge("models", "model_evaluations", "t", "b", "1", "N")
    ax.text(5.1, 4.35, "has", fontsize=9, style="italic", ha="center")
    ax.text(10.15, 3.15, "classifies", fontsize=9, style="italic", ha="center")
    ax.text(12.9, 5.2, "evaluated in", fontsize=9, style="italic")
    ax.text(0.4, 0.4, "Legend:  PK = primary key,  FK = foreign key,  1 / N = cardinality (one-to-many).   "
                       "predictions.job_id -> jobs ON DELETE CASCADE.",
            fontsize=9, color="#455a64")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "erd.png"), dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    context_diagram()
    erd()
    print("Diagrams written to", OUT)
