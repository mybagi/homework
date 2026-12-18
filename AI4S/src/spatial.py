"""Reproduce the spatial transcriptomics figures from Li et al. (2022).

Source data: https://doi.org/10.1038/s41592-022-01480-9, Fig. 2c and 2e.
Usage: python src/spatial.py --source data/sp2.xlsx --out output/figures
Python dependencies: matplotlib, numpy, scipy, openpyxl, Pillow.
Uses Matplotlib's bundled DejaVu Sans. The alignment auditor is optional.
"""
from pathlib import Path
import argparse
import json

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.text import Text
import numpy as np
from openpyxl import load_workbook
from PIL import Image
from scipy.stats import gaussian_kde

try:
    from audit_panel_alignment import require_matplotlib_panel_alignment
except ImportError:
    require_matplotlib_panel_alignment = None

ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
BLUE, TEAL, ORANGE, PURPLE = "#17639A", "#008577", "#CB5D2A", "#705AA3"
NEUTRAL, GUIDE, MISSING = "#8A9CAB", "#DEE4E7", "#D4DCE0"
METRICS = ["PCC", "SSIM", "RMSE", "JS"]
# All figure panels report descriptive summaries of published observations.
# No independence between genes is assumed, and no hypothesis test is applied.


def style():
    mpl.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["DejaVu Sans"],
        "font.size": 8, "pdf.fonttype": 42,
        "svg.fonttype": "none", "svg.hashsalt": "spatial-2022", "axes.linewidth": 0.65,
        "axes.spines.right": False, "axes.spines.top": False, "axes.labelsize": 8.2,
        "axes.labelpad": 3.1, "axes.edgecolor": "#26343B", "legend.frameon": False,
        "text.color": "black", "axes.labelcolor": "black", "axes.titlecolor": "black",
        "xtick.color": "black", "ytick.color": "black", "xtick.major.size": 2.3,
        "ytick.major.size": 2.3, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.major.pad": 2.3, "ytick.major.pad": 2.3, "xtick.labelsize": 7.7,
        "ytick.labelsize": 7.7, "figure.facecolor": "white", "axes.facecolor": "white",
        "savefig.facecolor": "white", "lines.solid_capstyle": "round",
        "path.simplify": False, "savefig.bbox": None
    })


def read_scores(path):
    book = load_workbook(path, data_only=True, read_only=True)
    table = list(book["Fig. 2c"].values)
    names = list(table[0][::6])
    assert len(names) == 8 and names[:2] == ["Tangram", "gimVI"]
    assert all(table[1][i+1:i+5] == ("PCC", "SSIM", "RMSE", "JS") for i in range(0, 48, 6))
    # Match by gene name. Do not assume each method is listed in identical order.
    genes = [row[0] for row in table[2:]]
    assert len(set(genes)) == len(genes) == 1000
    by_method = []
    for j in range(len(names)):
        pos = 6 * j
        scores = {r[pos]: r[pos+1:pos+5] for r in table[2:]}
        assert set(genes) == set(scores)
        by_method.append([scores[g] for g in genes])
    obs = np.array(by_method, dtype=float).transpose(1, 0, 2)
    rows = list(book["Fig. 2e"].values)
    book.close()
    assert rows[1][1:5] == ("PCC", "SSIM", "RMSE", "JS")
    rank = {(int(row[5][4:]), row[0]): row[1:5] for row in rows[2:]}
    assert len(rank) == 45 * 8 == len(rows[2:])
    # Fig. 2e contains rank scores, already oriented so that higher is better.
    pair = np.array([[[float(v) if v not in ("NA", None) else np.nan
                       for v in rank[i, name]] for name in names[:2]]
                     for i in range(1, 46)], dtype=float)
    return names, obs, pair[:, 0, :] - pair[:, 1, :]


def base(titles):
    fig, axes = plt.subplots(2, 2, figsize=(6.08, 4.84), dpi=300)
    fig.subplots_adjust(left=0.117, right=0.971, top=0.893, bottom=0.109,
                        wspace=0.446, hspace=0.755)
    for i, (letter, title) in enumerate(zip("abcd", titles)):
        x, y = 0.011 + (i % 2) * 0.506, 0.973 - (i // 2) * 0.4995
        fig.text(x, y, letter, fontsize=11, weight="bold", va="center", ha="left")
        fig.text(x + 0.036, y - 0.001, title, fontsize=9, weight="bold", va="center")
    return fig, axes.flatten()


def subtitle(ax, text):
    ax.text(0.5, 1.126, text, transform=ax.transAxes, fontsize=7.7, ha="center", va="center")


def legend(ax, series, y=1.125, space=1.1):
    handles = [Line2D([], [], marker=m, ls="none", markersize=5.4,
                      markeredgewidth=0, color=c, label=t) for m, c, t in series]
    ax.legend(handles=handles, ncol=len(handles), fontsize=7.7, loc="center",
              bbox_to_anchor=(0.5, y), borderaxespad=0, borderpad=0,
              handlelength=0.8, handletextpad=0.32, columnspacing=space)


def rows(ax, labels):
    ax.set_yticks(range(len(labels)), labels)
    ax.set_ylim(len(labels) - 0.45, -0.55)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=4)


def grid(ax, axis="x"):
    ax.set_axisbelow(True)
    ax.grid(axis=axis, color=GUIDE, linewidth=0.45)


def export(fig, output, stem):
    fig.canvas.draw()
    assert all(mpl.colors.to_hex(obj.get_color()) == "#000000"
               for obj in fig.findobj(Text) if obj.get_text())
    if require_matplotlib_panel_alignment is not None:
        require_matplotlib_panel_alignment(
            fig, json_out=output / f"{stem}.alignment.json",
            tolerance_pt=1.5, gutter_tolerance_pt=1.5, strict=True)
    else:
        # Verify the grid in display coordinates when running standalone.
        boxes = [a.get_window_extent().bounds for a in fig.axes]
        xywh = np.array(boxes) * (72.0 / fig.dpi)
        assert np.allclose(xywh[:, 2:], xywh[0, 2:], atol=1.5)
        assert np.allclose(xywh[:2, 0], xywh[2:, 0], atol=1.5)
        assert np.allclose(xywh[::2, 1], xywh[1::2, 1], atol=1.5)
    fig.savefig(output / f"{stem}.pdf", dpi=600)
    fig.savefig(output / f"{stem}.svg", dpi=600)
    fig.savefig(output / f"{stem}.png", dpi=600)
    with Image.open(output / f"{stem}.png") as image:
        small = image.resize((950, round(image.height * 950 / image.width)), Image.Resampling.LANCZOS)
        small.save(output / f"{stem}_view.png")
    plt.close(fig)


def plot_space(names, obs, out):
    """Figure 5: aggregate correlation, ranking breadth, and gene-specific disagreement."""
    fig, (a, b, c, d) = base(["Spatial correlation by method", "Method ranks across genes",
                               "Paired predictions by gene", "Better predictions by metric"])
    pcc = obs[:, :, 0]
    valid = np.isfinite(pcc).all(axis=1)
    assert valid.sum() == 997 and np.all(np.isfinite(obs[:, :2, :]))
    complete = pcc[valid]
    assert np.all(np.diff(np.sort(complete, axis=1), axis=1) > 0)
    rank = np.argsort(np.argsort(-complete, axis=1), axis=1)
    first, three = (rank == 0).sum(axis=0), (rank < 3).sum(axis=0)
    assert first.sum() == valid.sum() and three.sum() == 3 * valid.sum()
    # Density widths are normalized separately. Quartile lines show spread, not confidence.
    rows(a, names)
    a.set(xlim=(-0.40, 1.0), xticks=[-0.3, 0, 0.3, 0.6, 0.9], xlabel="Pearson correlation (PCC)")
    subtitle(a, "Medians (dots) and IQRs (bars)")
    for i, values in enumerate(pcc.T):
        x = values[np.isfinite(values)]
        xx = np.linspace(x.min(), x.max(), 250)
        kde = gaussian_kde(x)(xx)
        yy = 0.425 * kde / kde.max()
        color = (BLUE, TEAL)[i] if i < 2 else NEUTRAL
        a.fill_between(xx, i - yy, i + yy, linewidth=0.45, edgecolor=color,
                       facecolor=mpl.colors.to_rgba(color, 0.82 if i < 2 else 0.60))
        q1, med, q3 = np.quantile(x, [0.25, 0.5, 0.75])
        a.plot([q1, q3], [i, i], color="#203039", linewidth=1.65)
        a.plot(med, i, "o", ms=3.4, mfc="white", mec="#192832", mew=0.50)
    rows(b, names)
    grid(b)
    b.set(xlim=(-3, 100), xticks=range(0, 101, 20), xlabel="Percentage of 997 genes")
    legend(b, [("o", PURPLE, "Ranked first"), ("D", ORANGE, "In top three")])
    low, high = 100 * first / valid.sum(), 100 * three / valid.sum()
    for i, (l, h) in enumerate(zip(low, high)):
        b.plot([l, h], [i + .149, i - .149], color=NEUTRAL, linewidth=.95)
    b.plot(high, np.arange(8) - .149, "D", color=ORANGE, ms=4.2, mec="white", mew=0.35)
    b.plot(low, np.arange(8) + .149, "o", color=PURPLE, ms=4.8, mec="white", mew=0.35)
    x, y = pcc[:, 1], pcc[:, 0]
    diff = y - x
    c.set(xlim=(-0.13, 1.0), ylim=(-0.13, 1.0), xticks=np.arange(0, 1.01, .2),
          yticks=np.arange(0, 1.01, .2), xlabel="gimVI PCC", ylabel="Tangram PCC")
    legend(c, [("o", BLUE, f"Tangram higher ({(diff > 0).sum()})"),
               ("o", TEAL, f"gimVI higher ({(diff < 0).sum()})")], space=.8)
    c.plot([-.13, 1.0], [-.13, 1.0], color="#343C44", linestyle=(0, (3, 2)), lw=0.8)
    c.scatter(x, y, c=np.where(diff > 0, BLUE, TEAL), s=4.7, linewidth=0, alpha=.52)
    # PCC/SSIM: high values better. RMSE/JS: low values better.
    delta = (obs[:, 0, :] - obs[:, 1, :]) * np.array([1, 1, -1, -1])
    win, loss = (delta > 0).sum(axis=0), (delta < 0).sum(axis=0)
    assert np.all(win + loss == 1000)
    rows(d, METRICS)
    legend(d, [("s", BLUE, "Tangram"), ("s", TEAL, "gimVI")])
    for i, (one, two) in enumerate(zip(win, loss)):
        for start, size, col in ((0, one, BLUE), (one, two, TEAL)):
            d.barh(i, size, left=start, color=mpl.colors.to_rgba(col, .29),
                   edgecolor="white", height=.70, linewidth=.5)
            d.plot([start, start+size], [i-.35, i-.35], color=col, lw=1.35,
                   solid_capstyle="butt")
            d.text(start+size/2, i, str(size), ha="center", va="center", fontsize=8.3)
    d.set(xlim=(0, 1000), xticks=range(0, 1001, 250), xlabel="Number of genes")
    export(fig, out, "space")
    return {"methods": names, "PCC_n": np.isfinite(pcc).sum(axis=0).tolist(),
            "PCC_median": np.nanmedian(pcc, axis=0).tolist(),
            "rank_complete_n": int(valid.sum()), "rank_first": first.tolist(), "rank_top3": three.tolist(),
            "metrics": ["PCC", "SSIM", "RMSE", "JS"], "Tangram_better": win.tolist(),
            "gimVI_better": loss.tolist()}


def plot_paired(obs, ranks, out):
    """Figure 6: sensitivity to margin, observation unit and metric choice."""
    fig, (a, b, c, d) = base(["Distribution of PCC differences", "Sensitivity to the threshold",
                               "Higher-ranked method by dataset", "Agreement between metrics"])
    delta = obs[:, 0, 0] - obs[:, 1, 0]
    ordered = np.sort(delta)
    assert np.all(np.isfinite(delta)) and len(delta) == 1000
    y = np.arange(1, len(delta)+1) / len(delta) * 100
    margin = .05
    middle = int((abs(delta) <= margin).sum())
    subtitle(a, f"{middle} genes within ±{margin:.2f} (shaded)")
    a.set(xlim=(-.42, .85), ylim=(-1.5, 104), xticks=[-.4, -.2, 0, .2, .4, .6, .8],
          yticks=range(0, 101, 20), xlabel="PCC difference (Tangram − gimVI)", ylabel="Cumulative share of genes (%)")
    a.axvspan(-margin, margin, color="#D8EAE8", zorder=-3)
    x = np.r_[-.42, ordered, .85]
    a.step(x, np.r_[0, y, 100], where="post", color=BLUE, lw=1.45)
    for t, ha, shift, vertical in [(-margin, "right", -.042, 6), (margin, "left", .05, -6)]:
        v = (ordered <= t).mean() * 100
        a.plot([-.42, t], [v, v], ls=(0,(3,2)), color="#46565F", lw=.62)
        a.plot(t, v, "o", mfc=TEAL, mec="white", ms=4.5, mew=.5)
        a.text(t+shift, v+vertical, f"{v:.1f}%", ha=ha, va="center", fontsize=7.7)
    # At threshold t, a lead requires a strictly larger advantage than t.
    magnitudes = np.abs(delta)
    thresh = np.unique(np.r_[0, margin, .20, magnitudes[magnitudes < .20]])
    count_a = (delta[:, None] > thresh).sum(axis=0)
    count_b = (delta[:, None] < -thresh).sum(axis=0)
    legend(b, [("o", BLUE, "Tangram"), ("D", TEAL, "gimVI")])
    b.set(xlim=(-.004,.205), ylim=(0,630), xticks=[0,.05,.10,.15,.20],
          yticks=range(0,601,150), xlabel="PCC difference threshold", ylabel="Genes above threshold")
    grid(b, "y")
    b.axvline(margin, color="#54626C", ls=(0, (3, 2)), lw=.65)
    for count, col, mark, offset, align in [(count_a, BLUE, "o", (10, 11), "left"),
                                            (count_b, TEAL, "D", (-10, -10), "right")]:
        b.step(thresh, count, where="post", color=col, lw=1.32)
        at = count[np.isclose(thresh, margin)][0]
        b.plot(margin, at, marker=mark, ms=4.5, mfc=col, mec="white", mew=.5)
        b.annotate(str(at), xy=(margin,at), xytext=offset, textcoords="offset points",
                   va="center", ha=align, fontsize=7.8,
                   arrowprops=dict(arrowstyle="-", lw=.65, color=col))
    rows(c, METRICS)
    c.spines[:].set_visible(False)
    c.set(xticks=[1,10,20,30,40,45], xlim=(.5,45.5), xlabel="Dataset ID in the source study")
    c.tick_params(length=0, pad=3)
    legend(c, [("s", BLUE, "Tangram"), ("s", TEAL, "gimVI"), ("s", MISSING, "Missing")], space=.8)
    for (i,j), value in np.ndenumerate(ranks):
        color = BLUE if value > 0 else TEAL if value < 0 else MISSING
        c.add_patch(Rectangle((i+1-.454,j-.387), .908, .774, fc=color, ec="none"))
        if value < 0:
            c.plot(i+1, j, marker="o", mfc="white", mew=0, ms=2.2)
    keys = ["Tangram", "gimVI"]
    ok = np.isfinite(ranks).all(axis=1)
    assert ok.sum() == 40 and np.all(ranks[ok] != 0)
    match = np.zeros((2,2), dtype=int)
    for corr, sim in ranks[ok, :2]:
        match[int(corr < 0), int(sim < 0)] += 1
    subtitle(d, f"{ok.sum()} datasets with both metrics")
    d.set(xticks=[0,1], yticks=[0,1], xticklabels=keys, yticklabels=keys, xlim=(-.5,1.5),
          ylim=(1.5,-.5), xlabel="Higher SSIM rank", ylabel="Higher PCC rank")
    d.spines[:].set_visible(False)
    d.tick_params(length=0,pad=3.4)
    for (i, j), num in np.ndenumerate(match):
        col = PURPLE if i == j else ORANGE
        d.add_patch(Rectangle((j-.487,i-.480), .974,.96, color=mpl.colors.to_rgba(col,.08+.46*num/ok.sum()),
                              lw=0))
        d.text(j, i, str(num), ha="center", va="center", fontsize=12, weight="bold")
    export(fig, out, "paired")
    return {"paired_gene_delta": "PCC(Tangram) - PCC(gimVI)",
            "median_delta": float(np.median(delta)), "margin": margin,
            "within_margin": middle, "above_margin": int(sum(delta>margin)),
            "below_negative_margin": int(sum(delta < -margin)),
            "rank_available": np.isfinite(ranks).sum(axis=0).tolist(),
            "missing_datasets": (np.where(~ok)[0]+1).tolist(),
            "rank_Tangram_better": (ranks>0).sum(axis=0).tolist(),
            "rank_gimVI_better": (ranks<0).sum(axis=0).tolist(),
            "rank_agreement_rows_PCC_cols_SSIM": match.tolist()}


def main(source, output):
    output.mkdir(parents=True, exist_ok=True)
    style()
    names, data, pair = read_scores(source)
    summary = {"source_doi":"10.1038/s41592-022-01480-9",
               "Fig. 2c": plot_space(names, data, output),
               "Fig. 2e and Fig. 2c": plot_paired(data, pair, output)}
    (output / "space.audit.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "data" / "sp2.xlsx")
    parser.add_argument("--out", type=Path, default=ROOT / "output/figures")
    args = parser.parse_args()
    main(args.source, args.out)
