"""Compare regenerated scores with the seven original rows; check all test pairs."""
import csv
from .study import ROOT, OUT, METHODS

def read(path):
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def main():
    rows = read(OUT / 'detail.csv')
    expected = read(ROOT / 'assets' / 'summary.csv')
    ids = {x['id'] for x in rows}
    assert len(ids) == 15 and len(rows) == 105
    assert {(x['id'], x['method']) for x in rows} == {
        (i, m) for i in ids for m in METHODS}
    assert {r['method'] for r in expected} == set(METHODS)
    for target in expected:
        name = target['method']
        group = [r for r in rows if r['method']==name]
        for metric, tol in [('psnr', .02), ('ssim', .001), ('deltaE', .02),
                            ('scaledPSNR', .02), ('scaledSSIM', .001)]:
            actual = sum(float(r[metric]) for r in group) / len(group)
            assert abs(actual-float(target[metric])) < tol, (name, metric, actual)
        assert all((OUT / f'{i}_{name}.png').is_file() for i in ids)
    print('Passed: 105 outputs, 15 pairs, 7 methods, 35 summary checks.')

if __name__ == '__main__':
    main()
