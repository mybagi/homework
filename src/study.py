"""LOL-v1 paired evaluation. Ground-truth gain is used only for diagnostics."""
from pathlib import Path
from zipfile import ZipFile
import csv
import hashlib
import os
import numpy as np
import cv2 as cv
import torch
from torch.nn import functional as F
from skimage.color import rgb2lab, deltaE_ciede2000
from skimage.metrics import structural_similarity

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results'
cv.setNumThreads(1)
# Respect the available CPU count on small hosted runtimes.
torch.set_num_threads(min(4, os.cpu_count() or 1))
WEIGHT = ('a4395acb874f320375d9704997cef874'
          'eaaaaa26a1777ceb29a92b70f74c3612')
ARCHIVE = ('262643ec149e7961dca4b957d04601c9'
           'a49582cb863e9f4aa1ce7a6d878598fc')
METHODS = ('input', 'clahe', 'gamma', 'zero',
           'light', 'color', 'full')
TAUS = (0, 4, 8, 12, 16, 24, 32, 48)
POWERS = (0, .25, .50, .75, 1.0)

def table(file, head, rows):
    with (OUT / file).open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(head.split())
        w.writerows(rows)

def names(z, part):
    items = [n for n in z.namelist() if '/'+part+'/low/' in n
             and n.endswith('.png')]
    return sorted(items, key=lambda n: int(Path(n).stem))

def image(z, key):
    data = np.frombuffer(z.read(key), np.uint8)
    im = cv.imdecode(data, cv.IMREAD_COLOR)
    return cv.cvtColor(im, cv.COLOR_BGR2RGB).astype('f') / 255

def Y(x):
    return .299*x[..., 0] + .587*x[..., 1] + .114*x[..., 2]

def clip(x):
    return np.floor(x.clip(0, 1)*255 + .5).astype('f') / 255

def contrast(x):
    # Apply contrast-limited adaptive histogram equalization to luma only.
    y = Y(x)
    op = cv.createCLAHE(clipLimit=2., tileGridSize=(8, 8))
    new = op.apply(np.rint(y*255).astype('uint8')) / 255
    return clip(x + (new-y)[..., None])

def adjust(x, target):
    # Estimate the exponent from the input and the shared development-set target.
    y = Y(x)
    g = np.log(target) / np.log(np.clip(y.mean(), 1e-6, .999999))
    g = float(np.clip(g, .15, 1))
    u = y ** g
    gain = np.minimum((u+1/255)/(y+1/255), 8)
    c = cv.GaussianBlur(x-y[..., None], (7, 7), 1.5)
    return g, u, gain, c

def dct_filter(u, tau):
    if tau == 0:
        return u.copy()
    # Average four orthonormal 8 x 8 DCT grids offset by half a block.
    h, w = u.shape
    D = cv.dct(np.eye(8, dtype='f'), flags=cv.DCT_ROWS).T
    assert np.allclose(D[0], 1/np.sqrt(8))
    result = np.zeros_like(u)
    for dy in (0, 4):
        for dx in (0, 4):
            a = np.pad(u*255, ((dy, (-h-dy) % 8),
                               (dx, (-w-dx) % 8)), 'reflect')
            H, W = a.shape
            v = a.reshape(H//8, 8, W//8, 8).transpose(0, 2, 1, 3)
            f = D @ v @ D.T
            shrunk = np.sign(f)*np.maximum(np.abs(f)-tau, 0)
            shrunk[..., 0, 0] = f[..., 0, 0]
            b = D.T @ shrunk @ D
            b = b.transpose(0, 2, 1, 3).reshape(H, W)
            result += b[dy:dy+h, dx:dx+w] / (4*255)
    return result

def compose(u, gain, c, p):
    return clip(u[..., None]+c*(gain**p)[..., None])

@torch.inference_mode()
def zero(x, weights):
    # Follow the published Zero-DCE skip connections and eight curve updates.
    def conv(i, a):
        key = f'e_conv{i}.'
        return F.conv2d(a, weights[key+'weight'],
                        weights[key+'bias'], padding=1)
    u = torch.from_numpy(x).permute(2, 0, 1)[None]
    q = [u]
    for i in range(1, 5):
        q.append(conv(i, q[-1]).relu())
    a = q[-1]
    for i in (5, 6, 7):
        a = conv(i, torch.cat([q[8-i], a], dim=1))
        if i != 7:
            a = a.relu()
    for r in a.tanh().chunk(8, dim=1):
        u = u + r*(u.square()-u)
    return clip(u[0].permute(1, 2, 0).numpy())

def ssim(a, b):
    return structural_similarity(a, b, data_range=1.,
        gaussian_weights=True, sigma=1.5, win_size=11,
        use_sample_covariance=False)

def psnr(a, b):
    mse = np.mean((a-b)**2, dtype=np.float64)
    return -10*np.log10(mse)

def calibrate(z, dev):
    # Establish the target on all 485 development pairs. Tune on every tenth pair.
    data = []
    for k in dev:
        a = image(z, k)
        b = image(z, k.replace('/low/', '/high/'))
        assert a.shape == b.shape
        data.append([Path(k).stem, *a.shape, Y(a).mean(), Y(b).mean()])
    table('development.csv', 'id h w ch input ref', data)
    target = float(np.mean([v[-1] for v in data], dtype=np.float64))
    print(f'Estimated target luma on {len(dev)} development pairs. Tuning on {len(dev[::10])} pairs.', flush=True)
    rows = []
    for k in dev[::10]:
        x = image(z, k)
        gt = image(z, k.replace('/low/', '/high/'))
        g, u, gain, c = adjust(x, target)
        # Select the threshold on continuous luma before color synthesis or quantization.
        scores = [ssim(dct_filter(u, t), Y(gt)) for t in TAUS]
        rows.append([Path(k).stem, *scores])
    table('threshold.csv', 'id '+' '.join(map(str, TAUS)), rows)
    scores = np.array([v[1:] for v in rows]).mean(axis=0)
    tau = TAUS[np.argmax(scores)]
    rows = []
    for k in dev[::10]:
        x = image(z, k)
        gt = image(z, k.replace('/low/', '/high/'))
        g, u, gain, c = adjust(x, target)
        v = dct_filter(u, tau)
        scores = [psnr(compose(v, gain, c, p), gt) for p in POWERS]
        rows.append([Path(k).stem, *scores])
    table('power.csv', 'id '+' '.join(map(str, POWERS)), rows)
    scores = np.array([v[1:] for v in rows]).mean(axis=0)
    power = POWERS[np.argmax(scores)]
    return target, tau, power

def metrics(y, gt):
    a, b = Y(y), Y(gt)
    # Keep direct scores separate from diagnostics that use the reference mean.
    q = float(b.mean()/max(a.mean(), 1e-8))
    scaled = clip(q*y)
    lab1, lab2 = rgb2lab(y), rgb2lab(gt)
    de = deltaE_ciede2000(lab1, lab2).mean()
    return [psnr(y, gt), ssim(a, b), de, a.mean(), b.mean(),
            np.abs(a.mean()-b.mean())*255, q,
            psnr(scaled, gt), ssim(Y(scaled), b)]

def evaluate(z, test, settings, weights, *, show_scores=True):
    target, tau, power = settings
    rows = []
    for index, key in enumerate(test, 1):
        no = Path(key).stem
        x = image(z, key)
        g, u, gain, c = adjust(x, target)
        v = dct_filter(u, tau)
        images = [x, contrast(x), clip(x**.4), zero(x, weights),
                  clip(x+(u-Y(x))[..., None]),
                  compose(u, gain, c, power), compose(v, gain, c, power)]
        # Read the test reference only after all seven predictions are ready.
        gt = image(z, key.replace('/low/', '/high/'))
        assert x.shape == gt.shape
        for name, y in zip(METHODS, images):
            rows.append([no, name, g, *metrics(y, gt)])
            buf = cv.imencode('.png', np.rint(y[..., ::-1]*255)
                              .astype('uint8'))[1]
            buf.tofile(str(OUT / f'{no}_{name}.png'))
        print(f'Evaluated {index}/{len(test)} pairs (image {no}).', flush=True)
    head = 'psnr ssim deltaE mean ref bias q scaledPSNR scaledSSIM'
    table('detail.csv', 'id method gamma '+head, rows)
    report = []
    for m in METHODS:
        ar = [r[3:] for r in rows if r[1] == m]
        avg = np.asarray(ar).mean(axis=0)
        report.append([m, *avg])
        if show_scores:
            print(m, *[round(float(n), 4) for n in avg])
    table('summary.csv', 'method '+head, report)

def main():
    OUT.mkdir(exist_ok=True)
    print(f'CPU inference with {torch.get_num_threads()} PyTorch thread(s).', flush=True)
    for key, digest in [('lol.zip', ARCHIVE), ('Epoch99.pth', WEIGHT)]:
        with (ROOT / key).open('rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() != digest:
                raise ValueError(f'Incorrect SHA-256 for {key}')
    w = torch.load(ROOT/'Epoch99.pth', map_location='cpu',
                   weights_only=True)
    with ZipFile(ROOT/'lol.zip') as z:
        dev, test = names(z, 'our485'), names(z, 'eval15')
        assert (len(dev), len(test)) == (485, 15)
        settings = calibrate(z, dev)
        print('target tau power', *settings, flush=True)
        table('settings.csv', 'target tau power', [settings])
        evaluate(z, test, settings, w)

if __name__ == '__main__':
    main()
