"""Run the three numerical checks after `python -m src.study`.

From the repository root run `python -m src.validate`. The stored inputs and
results are read only. Temporary predictions are discarded on exit.
"""
import csv
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

import cv2 as cv
import numpy as np
import torch
from PIL import Image
from scipy.fft import dct, dctn, idctn
from scipy.ndimage import convolve1d

from . import study


def read_table(name):
    with (study.OUT / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def rgb(file):
    with Image.open(file) as im:
        return np.asarray(im.convert("RGB"))


class LowOnly:
    """Allow only low-light file reads. Hand the scorer a constant gray image."""

    def __init__(self, archive, keys):
        self.archive = archive
        self.low = set(keys)
        self.high = {k.replace("/low/", "/high/") for k in keys}
        self.reads = []
        self.gray = cv.imencode(".png", np.full((400, 600, 3), 128, np.uint8))[1].tobytes()

    def read(self, key):
        if key in self.high:
            return self.gray
        if key not in self.low:
            raise ValueError(f"Unexpected archive access: {key}")
        self.reads.append(key)
        return self.archive.read(key)


def check_inputs(archive, keys, settings, expected):
    view = LowOnly(archive, keys)
    weights = torch.load(study.ROOT / "Epoch99.pth", map_location="cpu", weights_only=True)
    original = study.OUT
    with TemporaryDirectory() as tmp:
        dest = Path(tmp)
        # Keep the gray-reference scores local to this check.
        print("Recomputing predictions with test references masked.", flush=True)
        with patch.object(study, "OUT", dest):
            study.evaluate(view, keys, settings, weights, show_scores=False)
        names = {f"{i}_{m}.png" for i, m in expected}
        if sorted(view.reads) != sorted(keys) or {f.name for f in dest.glob("*.png")} != names:
            raise AssertionError("Incomplete test inputs or predictions")
        changed = [n for n in sorted(names)
                   if (dest / n).read_bytes() != (original / n).read_bytes()]
        if changed:
            raise AssertionError(f"Predictions changed with reference masked: {changed}")
    print(f"Masked references: {len(view.reads)} low-light reads, "
          f"{len(names)} byte-identical PNGs.", flush=True)


def luminance(x):
    r, g, b = np.moveaxis(x, -1, 0)
    return 0.299*r + 0.587*g + 0.114*b


def psnr(x, y):
    residual = x.astype(np.float64) - y.astype(np.float64)
    return 20 * np.log10(np.sqrt(residual.size) / np.linalg.norm(residual.ravel()))


def ssim(x, y):
    # Population moments over 11 x 11 Gaussian windows with full image support.
    w = np.exp(-0.5 * (np.arange(-5, 6) / 1.5)**2)
    w /= w.sum()

    def mean(z):
        return convolve1d(convolve1d(z, w, axis=0), w, axis=1)[5:-5, 5:-5]

    a, b = mean(x), mean(y)
    vx, vy = mean(x*x) - a*a, mean(y*y) - b*b
    cov = mean(x*y) - a*b
    light = (2*a*b + .01**2) / (a*a + b*b + .01**2)
    structure = (2*cov + .03**2) / (vx + vy + .03**2)
    return (light * structure).mean(dtype=np.float64)


def lab(rgb_image):
    # sRGB to CIELAB using the same D65 white point and rounded XYZ constants.
    x = np.where(rgb_image > .04045, ((rgb_image + .055) / 1.055)**2.4, rgb_image / 12.92)
    matrix = np.array([[.412453, .357580, .180423],
                       [.212671, .715160, .072169],
                       [.019334, .119193, .950227]])
    t = (x @ matrix.T) / [.95047, 1., 1.08883]
    a, b, c = np.moveaxis(np.where(t > .008856, np.cbrt(t), 7.787*t + 16/116), -1, 0)
    return 116*b - 16, 500*(a - b), 200*(b - c)


def delta_e(x, y):
    """CIEDE2000 with unit parametric factors. Hue angles are in degrees."""
    l1, a1, b1 = lab(x)
    l2, a2, b2 = lab(y)
    chroma = (np.hypot(a1, b1) + np.hypot(a2, b2)) / 2
    gain = 1.5 - .5*np.sqrt(chroma**7 / (chroma**7 + 25.**7))
    c1, c2 = np.hypot(gain*a1, b1), np.hypot(gain*a2, b2)
    h1, h2 = [np.degrees(np.arctan2(b, gain*a)) % 360
              for a, b in ((a1, b1), (a2, b2))]
    dh = h2 - h1
    dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    h = np.where(c1*c2 == 0, h1 + h2, (h1 + dh/2) % 360)
    c, l = (c1 + c2)/2, (l1 + l2)/2
    t = (1 - .17*np.cos(np.radians(h - 30)) + .24*np.cos(np.radians(2*h))
         + .32*np.cos(np.radians(3*h + 6)) - .20*np.cos(np.radians(4*h - 63)))
    dl = (l2 - l1) / (1 + .015*(l - 50)**2 / np.sqrt(20 + (l - 50)**2))
    dc = (c2 - c1) / (1 + .045*c)
    hue = 2*np.sqrt(c1*c2)*np.sin(np.radians(dh/2)) / (1 + .015*c*t)
    rot = -2*np.sqrt(c**7 / (c**7 + 25.**7))
    rot *= np.sin(np.radians(60*np.exp(-((h - 275)/25)**2)))
    return np.sqrt(dl**2 + dc**2 + hue**2 + rot*dc*hue).mean()


def scores(x, y):
    a, b = luminance(x), luminance(y)
    q = b.mean() / max(a.mean(), 1e-8)
    scaled = np.floor(np.clip(q*x, 0, 1)*255 + .5) / 255
    return dict(psnr=psnr(x, y), ssim=ssim(a, b), mean=a.mean(), ref=b.mean(),
                bias=abs(a.mean() - b.mean())*255, q=q, scaledPSNR=psnr(scaled, y),
                scaledSSIM=ssim(luminance(scaled), b))


def check_metrics(archive, keys, expected):
    rows = read_table("detail.csv")
    if len(rows) != len(expected) or {(r["id"], r["method"]) for r in rows} != expected:
        raise AssertionError("Unexpected number or identity of test pairs")
    refs = {Path(k).stem: rgb(BytesIO(archive.read(k.replace("/low/", "/high/"))))
            for k in keys}
    # The published run stores float32 components. Double precision also
    # checks the effect of rounding near 8-bit quantization thresholds.
    limits = dict(psnr=1e-5, ssim=1e-5, mean=1e-6, ref=1e-6, bias=1e-4,
                  q=1e-5, scaledPSNR=5e-4, scaledSSIM=1e-5, deltaE=1e-3)
    for dtype in (np.float32, np.float64):
        maxima = {}
        for row in rows:
            filename = f"{row['id']}_{row['method']}.png"
            x = rgb(study.OUT / filename).astype(dtype) / 255
            y = refs[row["id"]].astype(dtype) / 255
            actual = scores(x, y)
            if dtype == np.float64:
                actual["deltaE"] = delta_e(x, y)
            for key, value in actual.items():
                err = abs(float(value) - float(row[key]))
                if not np.isfinite(err) or err > limits[key]:
                    raise AssertionError(f"{filename}: {key} absolute error {err:.6g}")
                maxima[key] = max(err, maxima.get(key, 0))
        print(f"{len(rows)} rows ({dtype.__name__}), maximum absolute differences:",
              " ".join(f"{k}={v:.6g}" for k, v in maxima.items()), flush=True)


def reference_dct(x, tau):
    """Compute the four grids with SciPy in normalized brightness units."""
    n, m = x.shape
    result = np.zeros((n, m))
    for j in (0, 4):
        for i in (0, 4):
            h, w = 8*((n+j+7)//8), 8*((m+i+7)//8)
            padded = np.pad(x.astype(np.float64), ((j, h-n-j), (i, w-m-i)), mode="reflect")
            blocks = np.lib.stride_tricks.sliding_window_view(padded, (8, 8))[::8, ::8]
            coeff = dctn(blocks, axes=(-2, -1), type=2, norm="ortho")
            removed = np.clip(coeff, -tau/255, tau/255)
            removed[..., 0, 0] = 0
            inv = idctn(coeff - removed, axes=(-2, -1), type=2, norm="ortho")
            frame = inv.swapaxes(1, 2).reshape(h, w)
            result += frame[j:j+n, i:i+m] / 4
    return result


def check_dct(archive, keys, settings):
    target, tau, _ = settings
    matrix = cv.dct(np.eye(8, dtype="f"), flags=cv.DCT_ROWS).T
    diffs = dict(basis=np.abs(matrix - dct(np.eye(8), axis=0, norm="ortho")).max(),
                 orthogonality=np.abs(matrix @ matrix.T - np.eye(8)).max(),
                 dc=np.abs(matrix[0] - np.sqrt(1/8)).max())
    rng = np.random.default_rng(42)
    arrays = [np.full((24, 24), .25, dtype="f"), np.eye(8, dtype="f"),
              rng.random((27, 65), dtype="f"), rng.random((15, 17), dtype="f")]

    def error(x, t):
        return np.abs(study.dct_filter(x, t) - reference_dct(x, t)).max()

    diffs["synthetic"] = np.max([error(x, t) for x in arrays for t in study.TAUS])
    errors = []
    for key in keys:
        x = rgb(BytesIO(archive.read(key))).astype("f") / 255
        _, u, _, _ = study.adjust(x, target)
        errors.append(error(u, tau))
    diffs["test"] = np.max(errors)
    print("DCT maximum absolute differences:",
          " ".join(f"{k}={v:.6g}" for k, v in diffs.items()))
    if any(not np.isfinite(v) or v > 1e-6 for v in diffs.values()):
        raise AssertionError("DCT and SciPy disagree")


def main():
    row, = read_table("settings.csv")
    settings = float(row["target"]), int(row["tau"]), float(row["power"])
    with ZipFile(study.ROOT / "lol.zip") as archive:
        keys = study.names(archive, "eval15")
        expected = {(Path(k).stem, m) for k in keys for m in study.METHODS}
        if len(keys) != 15 or len(expected) != 105:
            raise AssertionError("Expected 15 evaluation pairs and seven methods")
        check_inputs(archive, keys, settings, expected)
        check_metrics(archive, keys, expected)
        check_dct(archive, keys, settings)
    print("All three checks passed.")


if __name__ == "__main__":
    main()
