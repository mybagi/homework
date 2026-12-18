"""Reproduce Figure 4 on zero-shot evaluation of single-cell models.

Kedzierska et al. (2025), doi:10.1186/s13059-025-03574-x, Tables S1 and S6.
All scores use the full cell sets. The 10% subsample results are excluded.
Use --data to specify the workbook and --out to set the figure directory.
"""
import argparse
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
import numpy as np
from openpyxl import load_workbook
from PIL import Image

try:
    from audit_panel_alignment import require_matplotlib_panel_alignment
except ModuleNotFoundError as exc:
    if exc.name != "audit_panel_alignment":
        raise
    require_matplotlib_panel_alignment = None

BASE = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
BLUE, TEAL, ORANGE, PURPLE = "#17639A", "#008577", "#CB5D2A", "#705AA3"
GUIDE = "#D8E1E6"
SETS = ("Pancreas (16k)", "PBMC (12k)", "PBMC (95k)",
        "Immune (330k)", "Tabula Sapiens (483k)")
NAMES = ("Pancreas", "PBMC 12k", "PBMC 95k", "Immune", "Multi-organ")
MODELS = ("HVG", "Harmony", "scVI", "scGPT random", "scGPT kidney",
          "scGPT blood", "scGPT human", "Geneformer")


def read_scores(path):
    """Index full sets by model, metric and dataset. Omit the nested 8k pancreas subset."""
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        rows = list(book["TableS6"].values)
    finally:
        book.close()
    columns = [rows[1].index(name) for name in MODELS]
    metric = None
    scores = {}
    for row in rows[2:]:
        metric = row[0] or metric
        if row[1] in SETS and metric in ("AvgBIO", "Average batch"):
            scores[metric, row[1]] = np.array([row[col] for col in columns], float)
    bio = np.stack([scores["AvgBIO", data] for data in SETS])
    # PBMC 95k has a single batch. Panel d uses the multi-batch pancreas dataset.
    batch = scores["Average batch", SETS[0]]
    for x in (bio, batch):
        if not np.isfinite(x).all() or x.min() < 0 or x.max() > 1:
            raise ValueError("Full-set scores in Table S6 must lie between 0 and 1.")
    return bio, batch


def key(ax, items):
    for x, name, color, symbol in items:
        ax.plot(x, 1.10, marker=symbol, ms=5, color=color, lw=0,
                transform=ax.transAxes, clip_on=False)
        ax.text(x + .043, 1.10, name, fontsize=7.9, va="center",
                transform=ax.transAxes)


def rows_axis(ax):
    ax.set_yticks(range(len(SETS)), NAMES)
    ax.set_ylim(4.5, -.5)
    ax.tick_params(axis="y", length=0, pad=5)
    ax.spines.left.set_visible(False)


def matrix(ax, bio):
    rows_axis(ax)
    cols = [0, 1, 2, 6, 7]
    data = bio[:, cols]
    ax.set_xlim(-.5, 4.5)
    ax.set_xticks(range(5), ["HVG", "\nHarmony", "scVI", "\nscGPT", "Geneformer"])
    ax.tick_params(axis="x", length=0, pad=4, labelsize=7.8)
    ax.spines.bottom.set_visible(False)
    ax.text(.5, 1.10, "Mean score (AvgBIO)", transform=ax.transAxes,
            fontsize=8.2, ha="center", va="center")
    cmap = LinearSegmentedColormap.from_list(
        "retention", ["#F5FAFC", "#D8EEF0", "#A9DCD8", "#72BECB", "#539AC5"])
    for (i, j), score in np.ndenumerate(data):
        ax.add_patch(Rectangle((j-.486, i-.475), .972, .95,
                               color=cmap((score-.2)/.65), lw=0))
        ax.text(j, i, f"{score:.2f}", ha="center", va="center", fontsize=8.5,
                weight="bold" if score == data[i].max() else "normal")


def contrasts(ax, bio):
    rows_axis(ax)
    ax.set(xticks=[-.2, 0, .2, .4, .6], xlim=(-.54, .86),
           xlabel="ΔAvgBIO (scGPT − baseline)")
    key(ax, [(.085, "HVG", ORANGE, "D"), (.407, "Random weights", BLUE, "o")])
    ax.axvline(0, color="#7D8A92", lw=.8, ls=(0, (3, 2)))
    for col, dy, color, marker in [(0, -.16, ORANGE, "D"), (3, .16, BLUE, "o")]:
        delta = bio[:, 6] - bio[:, col]
        y = np.arange(len(SETS)) + dy
        ax.hlines(y, 0, delta, color=color, lw=1.45)
        ax.plot(delta, y, marker=marker, color=color, ms=5.2, ls="none")
        for value, level in zip(delta, y):
            label = f"{value:+.2f}".replace("-", "−")
            ax.annotate(label, (value, level), xytext=(5 if value > 0 else -5, 0),
                        textcoords="offset points", fontsize=7.6, va="center",
                        ha="left" if value > 0 else "right")


def pretrained(ax, bio):
    rows_axis(ax)
    ax.set(xlim=(.25, .85), xticks=np.arange(.3, .81, .1),
           xlabel="Cell-type preservation (AvgBIO)")
    key(ax, [(.028, "Kidney", TEAL, "^"), (.374, "Blood", PURPLE, "s"),
             (.679, "Human", BLUE, "o")])
    ax.grid(axis="x", lw=.6, color=GUIDE, zorder=0)
    ax.set_axisbelow(True)
    for col, dy, color, marker in [(4, -.22, TEAL, "^"), (5, 0, PURPLE, "s"),
                                    (6, .22, BLUE, "o")]:
        ax.plot(bio[:, col], np.arange(5)+dy, color=color, marker=marker,
                ms=5.5, ls="none", mec="white", mew=.45)


def pancreas(ax, bio, batch):
    ax.set(xlim=(.1, .92), xticks=[.2, .4, .6, .8],
           ylim=(.2, 1.02), yticks=[.2, .4, .6, .8, 1],
           xlabel="Cell-type preservation (AvgBIO)", ylabel="Batch integration score")
    ax.text(.5, 1.10, "Pancreas (≈16,000 cells)", transform=ax.transAxes,
            fontsize=8.2, ha="center", va="center")
    ax.set_axisbelow(True)
    for j, name, dx, dy, align, color, marker in (
        (3, "Random weights", 6, 0, "left", "#68777E", "s"),
        (1, "Harmony", 0, -10, "center", "#68777E", "v"),
        (0, "HVG", -6, 0, "right", ORANGE, "D"),
        (2, "scVI", -6, 5, "right", "#68777E", "^"),
        (6, "scGPT", 6, 3, "left", BLUE, "o"),
        (7, "Geneformer", 6, 0, "left", "#68777E", "P"),
    ):
        x, y = bio[0, j], batch[j]
        ax.plot(x, y, color=color, marker=marker, ls="none", ms=6, mec="white", mew=.5)
        ax.annotate(name, (x, y), xytext=(dx, dy), textcoords="offset points",
                    ha=align, va="center", fontsize=7.9)


def draw(data=BASE/"data/scores.xlsx", out=BASE/"output/figures"):
    bio, batch = read_scores(data)
    out = Path(out)
    out.mkdir(exist_ok=True, parents=True)
    settings = {"font.family": "sans-serif", "font.sans-serif": ["DejaVu Sans"],
                "font.size": 8.2, "pdf.fonttype": 42,
                "svg.fonttype": "none", "axes.labelsize": 8.3, "axes.labelpad": 4,
                "axes.spines.top": False, "axes.spines.right": False,
                "axes.linewidth": .7, "axes.edgecolor": "#52636D",
                "xtick.major.size": 2.6, "ytick.major.size": 2.6,
                "xtick.major.width": .65, "ytick.major.width": .65,
                "xtick.major.pad": 3, "ytick.major.pad": 3,
                "figure.facecolor": "white", "text.color": "black",
                "axes.labelcolor": "black", "xtick.color": "black", "ytick.color": "black"}
    with mpl.rc_context(settings):
        fig, axes = plt.subplots(2, 2, figsize=(6.08, 4.89), dpi=600)
        fig.subplots_adjust(left=.136, right=.978, top=.875, bottom=.099,
                            wspace=.50, hspace=.709)
        titles = ("Cell-type preservation", "scGPT versus two baselines",
                  "scGPT pretraining datasets", "Cell types and batch integration")
        for idx, (letter, title) in enumerate(zip("abcd", titles)):
            x = .010 + .507 * (idx % 2)
            y = .965 - .489 * (idx // 2)
            fig.text(x, y, letter, fontsize=11, weight="bold", va="center")
            fig.text(x+.042, y, title, fontsize=9, weight="bold", va="center")
        matrix(axes[0, 0], bio)
        contrasts(axes[0, 1], bio)
        pretrained(axes[1, 0], bio)
        pancreas(axes[1, 1], bio, batch)
        fig.canvas.draw()
        if require_matplotlib_panel_alignment is not None:
            require_matplotlib_panel_alignment(
                fig, json_out=out/"cell.alignment.json", strict=True,
                tolerance_pt=1.5, gutter_tolerance_pt=1.5)
        fig.savefig(out/"cell.pdf", dpi=600, facecolor="white")
        fig.savefig(out/"cell.svg", dpi=600, facecolor="white")
        fig.savefig(out/"cell.png", dpi=600, facecolor="white")
        plt.close(fig)
    with Image.open(out/"cell.png") as image:
        image.thumbnail((950, 950), Image.Resampling.LANCZOS)
        image.save(out/"cell_view.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=BASE/"data/scores.xlsx")
    parser.add_argument("--out", type=Path, default=BASE/"output/figures")
    options = parser.parse_args()
    draw(options.data, options.out)
