"""Reproduce Fig. 3. Shared configurations from Feng et al., Tables 5 and 6."""
import argparse
import csv
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import colors
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BLUE, TEAL, ORANGE, PURPLE, GRAY = "#17639A", "#008577", "#CB5D2A", "#705AA3", "#93A6B6"
SHORT = {
    "Enformer, hidden states": "Enformer hidden",
    "Enformer, output tracks": "Enformer output",
    "Sei, hidden states": "Sei hidden",
    "Sei, output tracks": "Sei output",
    "Caduceus-Ph, long sequence": "Caduceus-Ph (long)",
    "HyenaDNA-450K, long sequence": "HyenaDNA (long)",
}
HIGHLIGHTS = {"NT-v2": ORANGE, "Enformer hidden": BLUE,
              "Caduceus-Ph": PURPLE, "Sei hidden": TEAL}


def read_data(path):
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.reader(source)
        fields = next(reader)
        assert fields[1:] == ["Pathogenic", "eQTL", "sQTL", "paQTL", "ipaQTL"]
        rows = list(reader)
    names = [SHORT.get(r[0], r[0]) for r in rows]
    values = np.array([r[1:] for r in rows], dtype=float)
    assert values.shape == (11, 5) and len(set(names)) == len(names)
    assert np.all((values >= 0) & (values <= 1))
    return names, values


def draw(source, out):
    names, values = read_data(source)
    out.mkdir(exist_ok=True, parents=True)
    order = (-values).argsort(axis=0)
    ranks = order.argsort(axis=0) + 1
    assert tuple(ranks[names.index("NT-v2"), :2]) == (1, 8)
    assert tuple(ranks[names.index("Enformer hidden"), :2]) == (3, 1)
    mpl.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["DejaVu Sans"],
        "font.size": 8.0, "axes.labelsize": 8.1,
        "axes.spines.top": False, "axes.spines.right": False,
        "text.color": "black", "axes.labelcolor": "black", "xtick.color": "black",
        "ytick.color": "black", "axes.linewidth": .65, "xtick.major.size": 2.5,
        "xtick.major.width": .65, "xtick.major.pad": 2.6, "ytick.major.pad": 3,
        "svg.fonttype": "none", "pdf.fonttype": 42, "figure.facecolor": "white",
    })
    fig, axs = plt.subplots(2, 2, figsize=(6.08, 4.88))
    fig.subplots_adjust(left=.193, right=.984, top=.894, bottom=.103,
                        wspace=.715, hspace=.585)
    titles = ["Pathogenic vs. common variants", "eQTLs vs. matched controls",
              "Rank among 11 configurations", "AUROC by QTL type"]
    for i, label in enumerate(titles):
        x, y = .010 + .504*(i%2), .960 - .489*(i//2)
        fig.text(x,y,"abcd"[i],size=11,weight="bold",va="center")
        fig.text(x+.043,y,label,size=9.1,weight="bold",va="center")
    for col, ax in enumerate(axs[0]):
        ids = order[:,col]
        ax.set(xlim=(.5,.883), ylim=(10.7,-.65), xticks=[.5,.6,.7,.8],
               yticks=range(len(ids)), yticklabels=[names[k] for k in ids])
        ax.tick_params(axis="y",length=0,labelsize=7.5)
        ax.set_xlabel("Area under the ROC curve",labelpad=2.6)
        ax.spines.left.set_visible(False)
        for y,k in enumerate(ids):
            x = values[k,col]
            color = HIGHLIGHTS.get(names[k], GRAY)
            ax.hlines(y,.5,x,lw=1.35,color=color)
            ax.plot(x,y,"o",ms=4.8,c=color,mec="white",mew=.5)
            ax.text(x+.013,y,f"{x:.4f}",va="center",ha="left",size=7.5,
                    weight="bold" if y == 0 else "normal")
    c,d = axs[1]
    c.set(xlim=(-.06,1.16),ylim=(8.55,.45),xticks=[0,1],
          xticklabels=["Pathogenicity","eQTL"],yticks=[])
    c.spines[:].set_visible(False)
    c.tick_params(axis="both",length=0,pad=5)
    for name, color in HIGHLIGHTS.items():
        first,second = ranks[names.index(name),:2]
        c.plot([0,1],[first,second],c=color,lw=1.6,marker="o",ms=4.6,mew=.45,mec="white")
        c.text(-.055,first,f"{name}  {first}",va="center",ha="right",fontsize=7.5)
        c.text(1.082,second,str(second),va="center",ha="left",fontsize=8.2,weight="bold")
    grid = values[[names.index(n) for n in HIGHLIGHTS],1:]
    palette = colors.LinearSegmentedColormap.from_list("auc",["#F7F9FA","#BDE7DC","#6EB2CE"])
    d.imshow(grid,cmap=palette,aspect="auto",vmin=.47,vmax=.80)
    d.set(xticks=range(4),xticklabels=["eQTL","sQTL","paQTL","ipaQTL"],
          yticks=range(4),yticklabels=list(HIGHLIGHTS))
    d.tick_params(length=0,pad=4,labelsize=7.5)
    d.spines[:].set_visible(False)
    for i in range(3):
        d.axvline(i+.5,c="white",lw=1.25)
        d.axhline(i+.5,c="white",lw=1.25)
    for (i,j),v in np.ndenumerate(grid):
        d.text(j,i,f"{v:.3f}",ha="center",va="center",fontsize=7.7)
    fig.canvas.draw()
    assert all(colors.to_hex(t.get_color()) == "#000000" for t in fig.findobj(mpl.text.Text))
    try:
        from audit_panel_alignment import require_matplotlib_panel_alignment
    except ImportError:
        boxes = np.array([ax.get_position().bounds for ax in axs.flat])
        assert np.allclose(boxes[:,2:], boxes[0,2:])
    else:
        require_matplotlib_panel_alignment(fig,json_out=out/"ranks.alignment.json",strict=True)
    fig.savefig(out/"ranks.png",dpi=600)
    fig.savefig(out/"ranks.pdf",dpi=600)
    fig.savefig(out/"ranks.svg",dpi=600)
    plt.close(fig)
    with Image.open(out/"ranks.png") as im:
        im.thumbnail((950,950))
        im.save(out/"ranks_view.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,default=ROOT/"data/genome.csv")
    parser.add_argument("--out",type=Path,default=ROOT/"output/figures")
    args = parser.parse_args()
    draw(args.data,args.out)
