"""Compare individual LOL test scenes and quantify local luma errors.

Run python -m src.study first. Use --root for the directory containing lol.zip
and results, and --out for the figures and cases.csv. Coordinates are measured
in pixels from the top-left corner of each original image, starting at (0, 0).
"""

import argparse
import csv
from pathlib import Path
from zipfile import ZipFile

import cv2 as cv
import matplotlib as mpl
import numpy as np

mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle


# Select recognizable objects in the reference images before examining scores.
# Each crop covers 150 x 100 pixels. Scenes 22 and 23 share a textile detail.
WINDOWS = {
    1: (235, 78),     # Book spines behind glass
    22: (128, 125),   # Fabric folds and fine lines
    23: (128, 125),
    55: (308, 144),   # Printed packaging
    79: (400, 216),   # Metal bowls and stacked plates
    111: (330, 186),  # Perforated metal cylinder
    146: (346, 41),   # Overlapping hangers
    179: (182, 95),   # Colored threads and tassels
    493: (12, 37),    # Patterned fabric
    547: (130, 194),  # Printed text at an angle
    665: (99, 159),   # Display digits and grille
    669: (186, 64),   # Bowling pins and graphics above them
    748: (342, 232),  # Pool starting block
    778: (245, 152),  # Stadium seats
    780: (250, 111),  # Windows and reflections
}
WIDTH, HEIGHT = 150, 100
PANELS = (
    ("input", "Low-light input"), ("gamma", "Fixed gamma"), ("zero", "Zero-DCE"),
    ("light", "Luma only"), ("full", "Full method"), ("ref", "Reference"),
    ("color", "Before shrinkage (4x)"), ("full", "After shrinkage (4x)"),
    ("ref", "Reference (4x)"),
)


def decode(data):
    bgr = cv.imdecode(data, cv.IMREAD_COLOR)
    if bgr is None or bgr.shape != (400, 600, 3):
        raise ValueError("Expected a full-resolution 600 x 400 RGB image.")
    return cv.cvtColor(bgr, cv.COLOR_BGR2RGB)


def read_scene(root, archive, number):
    images = {}
    for method in ("input", "gamma", "zero", "light", "color", "full"):
        path = root / "results" / f"{number}_{method}.png"
        images[method] = decode(np.fromfile(path, dtype=np.uint8))
    name = f"lol_dataset/eval15/high/{number}.png"
    images["ref"] = decode(np.frombuffer(archive.read(name), dtype=np.uint8))
    return images


def luminance(rgb):
    a = rgb.astype(np.float32) / 255
    return .299 * a[..., 0] + .587 * a[..., 1] + .114 * a[..., 2]


def gradient(y):
    # Estimate gradients before cropping to avoid padding at the crop boundary.
    dx = cv.Sobel(y * 255, cv.CV_32F, 1, 0, scale=.125)
    dy = cv.Sobel(y * 255, cv.CV_32F, 0, 1, scale=.125)
    return np.hypot(dx, dy)


def errors(images, roi):
    """Return luma RMSE and mean absolute gradient-magnitude error on a 0-255 scale."""
    ref = luminance(images["ref"])
    g_ref = gradient(ref)
    rmse, grad = [], []
    for method in ("color", "full"):
        y = luminance(images[method])
        diff = (y[roi] - ref[roi]) * 255
        rmse.append(np.sqrt(np.mean(diff ** 2, dtype=np.float64)))
        grad.append(np.abs(gradient(y)[roi] - g_ref[roi]).mean(dtype=np.float64))
    return [*rmse, *grad]


def panel_figure(images, x, y, roi):
    # Equal panel sizes yield fourfold magnification of the bottom-row crops.
    fig, grid = plt.subplots(3, 3, figsize=(17 / 2.54, 13.2 / 2.54), dpi=420)
    fig.subplots_adjust(left=.002, right=.998, bottom=.006, top=.953,
                        wspace=.038, hspace=.205)
    for i, (ax, (method, label)) in enumerate(zip(grid.flat, PANELS)):
        rgb = images[method]
        ax.imshow(rgb if i < 6 else rgb[roi],
                  interpolation="bilinear" if i < 6 else "nearest")
        ax.set_axis_off()
        ax.set_title(f"({'abcdefghi'[i]})  {label}",
                     pad=5, fontsize=8.8, fontweight="bold", color="black")
        if i < 6:
            # A black underlay keeps the yellow box legible on bright surfaces.
            for line, colour in ((1.05, "black"), (.60, "#FFE058")):
                ax.add_patch(Rectangle((x-.5, y-.5), WIDTH, HEIGHT, fill=False,
                                       linewidth=line, edgecolor=colour))
    fig.canvas.draw()
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=Path("cases"))
    parser.add_argument("--vector", action="store_true",
                        help="Also export PDF and SVG with vector labels and crop boxes.")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    mpl.rcParams.update({"font.family": "DejaVu Sans", "text.color": "black",
                         "figure.facecolor": "white", "savefig.facecolor": "white",
                         "axes.titlecolor": "black", "pdf.fonttype": 42,
                         "svg.fonttype": "none"})
    cv.setNumThreads(1)
    rows = []
    with ZipFile(args.root / "lol.zip") as z:
        for number, (x, y) in WINDOWS.items():
            images = read_scene(args.root, z, number)
            roi = np.s_[y:y+HEIGHT, x:x+WIDTH]
            rows.append([number, x, y, WIDTH, HEIGHT, *errors(images, roi)])
            fig = panel_figure(images, x, y, roi)
            if args.vector:
                fig.savefig(args.out / f"case_{number}.pdf", dpi=300)
                fig.savefig(args.out / f"case_{number}.svg", dpi=300)
            fig.savefig(args.out / f"case_{number}.png", dpi=420)
            plt.close(fig)

    with (args.out / "cases.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("id", "x", "y", "w", "h", "roi_color_rmse", "roi_full_rmse",
                         "roi_color_grad", "roi_full_grad"))
        writer.writerows(rows)


if __name__ == "__main__":
    main()
