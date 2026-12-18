"""Reproduce the calmodulin geometry and structure accuracy figures.

Data inputs are 1CLL chain A, its transparent ribbon rendering, and published
summary statistics. Source DOIs are recorded beside the numerical inputs.
"""

import argparse
import os
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import colors as mcol, font_manager
from matplotlib.lines import Line2D
from matplotlib.text import Text
import numpy as np
from PIL import Image
from scipy.stats import gaussian_kde

ROOT = Path(__file__).resolve().parents[1]
BLUE, TEAL, ORANGE, VIOLET = "#17639A", "#008577", "#CB5D2A", "#705AA3"
INK = "#000000"
W, H = 6.08 * 72, 4.8 * 72
PH = 113.0


def fonts():
    available = {entry.name for entry in font_manager.fontManager.ttflist}
    latin = next(
        (f for f in ("Arial", "Liberation Sans", "Arimo") if f in available),
        "DejaVu Sans",
    )
    if filename := os.environ.get("CJK_FONT", str(ROOT / "assets" / "FigureSans.ttf")):
        font = Path(filename).expanduser()
        if not font.is_file():
            raise FileNotFoundError(f"CJK_FONT does not point to a font file: {font}")
        font_manager.fontManager.addfont(str(font))
        cjk = font_manager.FontProperties(fname=str(font)).get_name()
    else:
        candidates = (
            "Microsoft YaHei",
            "Noto Sans CJK SC",
            "Noto Sans SC",
            "Source Han Sans SC",
            "PingFang SC",
            "WenQuanYi Zen Hei",
            "SimHei",
            "Noto Sans CJK JP",
        )
        cjk = next((f for f in candidates if f in available), None)
        if cjk is None:
            raise RuntimeError(
                "Install a Chinese font or set CJK_FONT to a Noto Sans CJK SC font file."
            )
    print(f"Fonts: {latin}, {cjk}")
    return [latin, cjk]


def configure():
    mpl.rcParams.update(
        {
            "font.family": fonts(),
            "font.size": 8.0,
            "pdf.fonttype": 42,
            "svg.fonttype": "none",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.linewidth": 0.62,
            "axes.labelsize": 8.2,
            "axes.labelpad": 3.0,
            "legend.frameon": False,
            "text.color": INK,
            "axes.labelcolor": INK,
            "axes.edgecolor": "#354652",
            "xtick.color": INK,
            "ytick.color": INK,
            "xtick.major.size": 2.6,
            "ytick.major.size": 2.6,
            "xtick.major.width": 0.6,
            "ytick.major.width": 0.6,
            "xtick.major.pad": 2.7,
            "ytick.major.pad": 3.5,
            "lines.solid_capstyle": "round",
            "figure.facecolor": "white",
        }
    )


def at(ax, x, y, s, fs=8.0, ha="left", **kw):
    PW = ax.get_position().width * W
    return ax.text(
        x / PW,
        y / PH,
        s,
        transform=ax.transAxes,
        ha=ha,
        va="center",
        fontsize=fs,
        clip_on=False,
        color=INK,
        **kw,
    )


def canvas(titles, PW):
    fig = plt.figure(figsize=(6.08, 4.80), dpi=300)
    out = []
    for ix, t in enumerate(titles):
        x = 46 + ix % 2 * 218
        y = 205.5 - ix // 2 * 173
        ax = fig.add_axes([x / W, y / H, PW / W, PH / H], label=chr(97 + ix))
        at(
            ax,
            -42,
            PH + 16.2,
            chr(97 + ix),
            fs=11,
            fontfamily=mpl.rcParams["font.family"][0],
            weight="bold",
        )
        at(ax, -25, PH + 15.7, t, fs=9, weight="bold")
        out.append(ax)
    return fig, out


def save(fig, axes, name, out):
    # Match comparable panel extents and label placement before exporting.
    fig.canvas.draw()
    bounds = np.array([a.get_position().bounds for a in axes]) * [W, H, W, H]
    if (
        not np.allclose(bounds[:, 2:], bounds[0, 2:])
        or not np.allclose(bounds[[0, 1], 0], bounds[[2, 3], 0])
        or not np.allclose(bounds[[0, 2], 1], bounds[[1, 3], 1])
    ):
        raise ValueError("Panels do not share a consistent 2-by-2 layout")
    for t in fig.findobj(Text):
        assert mcol.to_hex(t.get_color()) == INK
        assert t.get_fontsize() >= 7.5
    fig.savefig(out / (name + ".pdf"), dpi=600, facecolor="white")
    fig.savefig(out / (name + ".svg"), dpi=600, facecolor="white")
    fig.savefig(out / (name + ".png"), dpi=600, facecolor="white")
    with Image.open(out / (name + ".png")) as img:
        img.resize(
            (950, round(950 * img.height / img.width)), Image.Resampling.LANCZOS
        ).save(out / (name + "_view.png"))
    plt.close(fig)


def swatch(ax, x, y, col, label):
    PW = ax.get_position().width * W
    ax.add_line(
        Line2D(
            [x / PW, (x + 8) / PW],
            [y / PH, y / PH],
            color=col,
            linewidth=3.1,
            transform=ax.transAxes,
            clip_on=False,
        )
    )
    at(ax, x + 13, y, label, fs=7.65)


def cam(pdb, ribbon, out):
    PW = 140.0
    # DOI 10.1016/0022-2836(92)90324-D, PDB 1CLL, A chain.
    raw = pdb.read_text(encoding="ascii").splitlines()
    rows = [
        r
        for r in raw
        if r.startswith("ATOM")
        and r[21] == "A"
        and r[12:16].strip() == "CA"
        and r[16] in " A"
    ]
    coords = np.array([[float(r[k : k + 8]) for k in (30, 38, 46)] for r in rows])
    nums = np.array([int(r[22:26]) for r in rows])
    if not np.array_equal(nums, np.arange(4, 148)):
        raise ValueError(
            "Expected residues 4 through 147 of chain A from the 1CLL PDB file."
        )
    dist = np.linalg.norm(coords[:, None, :] - coords[None, :, :], axis=2)
    i, j = np.triu_indices(len(nums), k=1)
    pair = dist[i, j]
    groups = [
        pair[nums[j] <= 64],
        pair[nums[i] >= 93],
        pair[(nums[i] <= 64) & (nums[j] >= 93)],
    ]
    assert [len(v) for v in groups] == [1830, 1485, 3355]
    assert np.allclose(np.round([np.median(v) for v in groups], 1), [15.8, 14.2, 43.8])
    assert pair.size == 10296 and np.isfinite(pair).all()
    fig, axes = canvas(
        [
            "钙调蛋白的晶体构象",
            "残基间的距离矩阵",
            "末端区域内与区域间的距离",
            "序列间隔与空间距离",
        ],
        PW,
    )
    a, b, c, d = axes
    a.axis("off")
    with Image.open(ribbon) as source:
        crystal = source.convert("RGBA")
        crystal = crystal.crop(crystal.getchannel("A").getbbox())
    ar = crystal.height / crystal.width
    width = min(187.0, 85 / ar)
    height = width * ar
    imax = a.inset_axes(
        [
            (0.5 * PW - 0.5 * width - 5) / PW,
            (PH - height + 3) / PH,
            width / PW,
            height / PH,
        ]
    )
    imax.imshow(crystal, interpolation="antialiased")
    imax.axis("off")
    for z, (col, lab) in enumerate(
        [
            (BLUE, "氨基端  4–64"),
            ("#8797AC", "中央螺旋  65–92"),
            (TEAL, "羧基端  93–147"),
            ("#ED9000", "结合的钙离子"),
        ]
    ):
        swatch(a, -21 + 90 * (z % 2), 10 - 15 * (z // 2), col, lab)
    b.axis("off")
    # Square matrix in the panel, with a separate vertical legend; no rescaling of measured distances.
    mat = b.inset_axes([10 / PW, 0, PH / PW, 1])
    cmap = mcol.LinearSegmentedColormap.from_list(
        "distance",
        [
            "#103F69",
            BLUE,
            "#178E9A",
            "#93D4C2",
            "#EAF3DA",
            "#F6CD8C",
            ORANGE,
            "#8A3715",
        ],
    )
    hm = mat.imshow(
        dist,
        cmap=cmap,
        extent=[3.5, 147.5, 147.5, 3.5],
        interpolation="none",
        vmin=0,
        vmax=65,
    )
    for q in [64.5, 92.5]:
        mat.axhline(q, lw=0.72, color="white")
        mat.axvline(q, lw=0.72, color="white")
    mat.set(
        xticks=[4, 35, 65, 92, 120, 147],
        yticks=[4, 35, 65, 92, 120, 147],
        xlabel="残基编号",
        ylabel="残基编号",
    )
    mat.tick_params(labelsize=7.55)
    cbax = b.inset_axes([137 / PW, 0, 6.5 / PW, 1])
    cb = fig.colorbar(hm, cax=cbax, ticks=[0, 15, 30, 45, 60])
    cb.outline.set_visible(False)
    cbax.tick_params(labelsize=7.6)
    at(b, 145, -13, "Å", ha="center")
    # Violin density of unordered residue pairs only. KDE with fixed 1 A standard deviation,
    # truncated to observed support. Round markers show median, horizontal lines show quartiles.
    for y, (v, col) in enumerate(zip(groups, [BLUE, TEAL, VIOLET])):
        xl, xm, xh = np.percentile(v, [25, 50, 75])
        grid = np.linspace(v.min(), v.max(), 300)
        kde = gaussian_kde(v, bw_method=1.0 / np.std(v, ddof=1))
        q = kde(grid)
        q = 0.32 * q / q.max()
        c.fill_between(
            grid, y - q, y + q, fc=mcol.to_rgba(col, 0.29), edgecolor=col, lw=0.85
        )
        c.hlines(y, xl, xh, color=col, lw=2.7)
        c.scatter([xm], [y], s=24, zorder=5, color=col, ec="white", lw=0.62)
        c.text(xm, y - 0.493, f"{xm:.1f}", ha="center", va="center", size=7.9)
    c.set(
        xlim=[0, 66],
        ylim=[2.49, -0.74],
        yticks=[0, 1, 2],
        yticklabels=["氨基端内", "羧基端内", "两端之间"],
        xticks=[0, 15, 30, 45, 60],
        xlabel="空间距离（Å）",
    )
    c.tick_params(axis="y", length=0, pad=5)
    c.spines["left"].set_visible(False)
    # All pairs, including the central helix. 3 residue indices x 2 A per bin, with log count color scale.
    hist, xe, ye = np.histogram2d(
        j - i, pair, bins=[np.arange(0.5, 145, 3), np.arange(0, 67, 2)]
    )
    assert int(hist.sum()) == pair.size
    heat = mcol.LinearSegmentedColormap.from_list(
        "pairs", ["#DDEBED", "#82D0BF", TEAL, BLUE, VIOLET, "#342454"]
    )
    hm2 = d.pcolormesh(
        xe,
        ye,
        np.ma.masked_equal(hist.T, 0),
        norm=mcol.LogNorm(1, 225),
        cmap=heat,
        edgecolors="none",
    )
    d.set(
        xlim=[0, 145],
        ylim=[0, 66],
        xticks=[0, 35, 70, 105, 140],
        yticks=[0, 15, 30, 45, 60],
        xlabel="残基编号之差",
        ylabel="空间距离（Å）",
    )
    cbax2 = d.inset_axes([145 / PW, 0, 5 / PW, 1])
    cb2 = fig.colorbar(hm2, cax=cbax2, ticks=[1, 5, 20, 100, 200], format="%d")
    cb2.outline.set_visible(False)
    cbax2.minorticks_off()
    cbax2.tick_params(labelsize=7.5)
    at(d, 157, -14, "频数", ha="center", fs=7.6)
    print(
        "1CLL median distances (N, C, cross), A:",
        np.round([np.median(v) for v in groups], 1),
    )
    print(
        "1CLL by gap 40: n, min and max",
        int(np.sum(j - i == 40)),
        pair[j - i == 40].min(),
        pair[j - i == 40].max(),
    )
    save(fig, axes, "cam", out)


def conf(out):
    PW = 151.0
    fig, axes = canvas(
        [
            "盲测中的结构域主链偏差",
            "两组样本的局部置信度构成",
            "不同置信度下的坐标偏差",
            "偏差超过 2 Å 的残基比例",
        ],
        PW,
    )
    a, b, c, d = axes
    # Jumper et al., doi:10.1038/s41586-021-03819-2, Fig. 1a, 87 CASP14 domains; 95% bootstrap CI (10000 resamples) for the median.
    for y, (label, m, lo, hi, col) in enumerate(
        [("AlphaFold2", 0.96, 0.85, 1.16, BLUE), ("次优方法", 2.8, 2.7, 4.0, VIOLET)]
    ):
        a.hlines(y, lo, hi, color=col, lw=1.25)
        a.vlines([lo, hi], y - 0.075, y + 0.075, lw=0.9, color=col)
        a.scatter([m], [y], s=34, facecolor=col, ec="white", lw=0.65, zorder=4)
        a.text(m, y - 0.235, f"{m:g}", size=8.2, va="center", ha="center")
    a.set(
        xlim=[0, 4.35],
        ylim=[1.43, -0.58],
        xticks=[0, 1, 2, 3, 4],
        yticks=[0, 1],
        yticklabels=["AlphaFold2", "次优方法"],
        xlabel="均方根偏差中位数（Å）",
    )
    name_pad = 1.8 if mpl.rcParams["font.family"][0] == "DejaVu Sans" else 4.0
    a.tick_params(axis="y", length=0, pad=name_pad, labelsize=7.5)
    a.spines["left"].set_visible(False)
    # Rounded percentages from Tunyasuvunakool et al., doi:10.1038/s41586-021-03828-1,
    # and Terwilliger et al., doi:10.1038/s41592-023-02087-4.
    # Human data 36 very high, 58 at least confident; validation 86, 10, 2, 2.
    composition = np.array([[36, 58 - 36, 100 - 58], [86, 10 + 2, 2]])
    assert np.all(composition.sum(axis=1) == 100)
    for k, (col, lab) in enumerate(
        zip([BLUE, TEAL, ORANGE], ["> 90", "70–90", "< 70"])
    ):
        swatch(b, -8 + k * 55, PH - 5, col, lab)
    b.patch.set_visible(False)
    for iy, vals in enumerate(composition):
        start = 0.0
        for count, col in zip(vals, [BLUE, TEAL, ORANGE]):
            b.barh(iy, count, 0.32, left=start, color=col, edgecolor="white", lw=0.55)
            b.text(
                start + count / 2 + ({12: -2.5, 2: 2.5}.get(int(count), 0)),
                iy - 0.31,
                f"{count}%",
                ha="center",
                va="center",
                size=7.7,
            )
            start += count
    b.set(
        xlim=[0, 100],
        ylim=[1.49, -0.94],
        xticks=[0, 25, 50, 75, 100],
        yticks=[0, 1],
        yticklabels=["人类蛋白质组", "晶体结构样本"],
        xlabel="各组残基占比（%）",
    )
    b.tick_params(axis="y", length=0, pad=4, labelsize=7.6)
    b.spines["left"].set_visible(False)
    # Terwilliger et al., Table 1, all values describe residue groups, not full models.
    for idx, (ax, vals, ticks, xmax, xlab) in enumerate(
        [
            (c, [0.6, 1.1, 1.5, 3.5], [0, 1, 2, 3, 4], 4.3, "坐标偏差中位数（Å）"),
            (d, [10, 22, 33, 77], [0, 20, 40, 60, 80], 93, "组内残基占比（%）"),
        ]
    ):
        ax.set(
            xlim=[0, xmax],
            ylim=[3.54, -0.54],
            yticks=range(4),
            yticklabels=["> 90", "80–90", "70–80", "< 70"],
            xticks=ticks,
            xlabel=xlab,
            ylabel="局部置信度",
        )
        ax.tick_params(axis="y", length=0, pad=4)
        ax.spines["left"].set_visible(False)
        for y, (col, v) in enumerate(zip([BLUE, TEAL, TEAL, ORANGE], vals)):
            if idx == 0:
                ax.hlines(y, 0, v, lw=1.7, color=col)
                ax.scatter([v], [y], s=32, fc=col, ec="white", lw=0.68, zorder=4)
            else:
                ax.barh(y, v, 0.48, color=col)
            ax.text(
                v + (0.055 if not idx else 0.033) * xmax,
                y,
                f"{v:g}" + ("%" if idx else ""),
                ha="left",
                va="center",
                size=8.0,
            )
    save(fig, axes, "conf", out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pdb",
        type=Path,
        default=ROOT / "data" / "calmodulin.pdb",
        help="1CLL in PDB format",
    )
    parser.add_argument(
        "--ribbon",
        type=Path,
        default=ROOT / "assets" / "ribbon.png",
        help="Transparent 1CLL rendering (PNG)",
    )
    parser.add_argument(
        "--out", type=Path, default=ROOT / "output" / "figures", help="Output directory"
    )
    args = parser.parse_args()
    for path in (args.pdb, args.ribbon):
        if not path.is_file():
            parser.error(f"Missing input: {path}")
    args.out.mkdir(parents=True, exist_ok=True)
    configure()
    cam(args.pdb, args.ribbon, args.out)
    conf(args.out)


if __name__ == "__main__":
    main()
