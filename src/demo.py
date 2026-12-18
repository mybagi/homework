"""Small CPU demonstration. The reference is read after prediction only."""
import argparse
import csv
from pathlib import Path
import cv2 as cv
import numpy as np
from .study import ROOT, adjust, dct_filter, compose, clip, Y, metrics

EXAMPLES = ROOT / 'assets' / 'example'

def rgb(path):
    raw = np.fromfile(path, dtype=np.uint8)
    im = cv.imdecode(raw, cv.IMREAD_COLOR)
    if im is None:
        raise ValueError(f'Invalid image: {path}')
    return cv.cvtColor(im, cv.COLOR_BGR2RGB).astype('f') / 255

def settings():
    with (ROOT/'assets/settings.csv').open(encoding='utf-8-sig') as f:
        s = next(csv.DictReader(f))
    return float(s['target']), float(s['tau']), float(s['power'])

def enhance(img, tau=None, power=None):
    target, default_tau, default_power = settings()
    tau = default_tau if tau is None else tau
    power = default_power if power is None else power
    g, u, gain, c = adjust(img, target)
    pred = compose(dct_filter(u, tau), gain, c, power)
    return {'input':img, 'gamma':clip(img ** .4),
            'light':clip(img + (u-Y(img))[..., None]),
            'color':compose(u, gain, c, power), 'full':pred}, g

def compare(predictions, reference):
    labels = ['method','PSNR','SSIM','deltaE','mean','ref','MAE_mean',
              'q','adjusted_PSNR','adjusted_SSIM']
    return [dict(zip(labels, [key]+metrics(pred, reference)))
            for key, pred in predictions.items()]

def save_demo(folder, outputs, report):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for key, image in outputs.items():
        buf = cv.imencode('.png', np.rint(image[...,::-1]*255).astype('uint8'))[1]
        buf.tofile(str(folder / f'{key}.png'))
    if report:
        with (folder/'metrics.csv').open('w', newline='', encoding='utf-8-sig') as f:
            w=csv.DictWriter(f, fieldnames=report[0])
            w.writeheader()
            w.writerows(report)

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--sample', choices=(179,665,780), type=int, default=665)
    p.add_argument('--image', type=Path, help='Input photo instead of a paired example')
    p.add_argument('--out', type=Path, default=ROOT/'demo')
    args = p.parse_args()
    result, g = enhance(rgb(args.image or EXAMPLES/f'{args.sample}_low.png'))
    print(f'Exposure exponent: {g:.5f}')
    report = []
    if not args.image:
        report=compare(result, rgb(EXAMPLES/f'{args.sample}_high.png'))
        for r in report:
            print(f"{r['method']:<6}  PSNR {r['PSNR']:.4f}  SSIM {r['SSIM']:.4f}")
    save_demo(args.out/('custom' if args.image else str(args.sample)), result, report)
