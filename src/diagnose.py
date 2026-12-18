"""Compute paired differences and regional gradient errors from saved predictions."""
from .study import OUT, ROOT, Y, ZipFile, image, table, csv, cv, np


def read(n):
    with (OUT / (n+'.csv')).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def load(i, m):
    if m == 'ref':
        with ZipFile(ROOT/'lol.zip') as z:
            return image(z, f'lol_dataset/eval15/high/{i}.png')
    buf = np.fromfile(OUT / f'{i}_{m}.png', dtype=np.uint8)
    return cv.imdecode(buf, 1)[..., ::-1].astype('f') / 255

def grad(x):
    u = Y(x) * 255
    dx = cv.Sobel(u, cv.CV_32F, 1, 0, scale=.125)
    dy = cv.Sobel(u, cv.CV_32F, 0, 1, scale=.125)
    return np.hypot(dx, dy)

D = {(int(r['id']), r['method']): r for r in read('detail')}
ids = sorted({i for i, _ in D})
def series(m, col):
    return np.array([float(D[i,m][col]) for i in ids])

def getdiag():
    stats = []
    for i in ids:
        b = load(i, 'ref')
        v = grad(b)
        mask1,mask2 = v <= np.percentile(v,25),v>=np.percentile(v,90)
        for m in ('input','gamma','zero','light','color','full'):
            a = load(i,m)
            dy = (Y(a)-Y(b))*255
            gg = np.abs(grad(a)-v)
            mse = np.mean(dy**2)
            stats.append([i,m,dy.mean(),mse,dy.mean()**2/mse,
                          gg[mask1].mean(),gg[mask2].mean(),
                          (a.max(axis=2)==1).mean()*100])
    table('regions.csv','id method bias mse share flat edge white',stats)

def paired():
    arr = []
    for s,t in [('light','color'),('color','full'),
                ('zero','full'),('gamma','full')]:
        for met in ['psnr','ssim','deltaE','scaledPSNR','scaledSSIM']:
            d=series(t,met)-series(s,met)
            loo=(sum(d)-d)/(len(d)-1)
            arr.append([s,t,met,d.mean(),np.median(d),sum(d>0),
                        min(loo),max(loo),ids[np.argmin(d)],ids[np.argmax(d)]])
    table('paired.csv','before after metric mean median positive min max worst best',arr)

def main_diag():
    getdiag()
    paired()

if __name__=='__main__':
    main_diag()
