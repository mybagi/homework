"""Fetch the public LOL-v1 archive and Zero-DCE checkpoint; verify before use."""
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import URLError
from shutil import copyfileobj
from time import sleep
from .study import ARCHIVE, ROOT, WEIGHT
import argparse
import hashlib
import tempfile

URLS = {
    'lol.zip': (ARCHIVE, [
        'https://www.kaggle.com/api/v1/datasets/download/soumikrakshit/lol-dataset',
        'https://api.kaggle.com/v1/datasets/download/soumikrakshit/lol-dataset',
    ]),
    'Epoch99.pth': (WEIGHT, [
        'https://raw.githubusercontent.com/Li-Chongyi/Zero-DCE/master/Zero-DCE_code/snapshots/Epoch99.pth',
        'https://github.com/Li-Chongyi/Zero-DCE/raw/refs/heads/master/Zero-DCE_code/snapshots/Epoch99.pth',
    ]),
}

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def prepare(name):
    target = ROOT / name
    expected, urls = URLS[name]
    if target.exists():
        if digest(target) != expected:
            raise ValueError(f'{name}: unexpected checksum. Keep a backup and supply the original file.')
        print(name, 'verified')
        return target
    for attempt in range(2):
        for url in urls:
            partial = None
            try:
                request = Request(url, headers={'User-Agent': 'LowLight/1.0'})
                with urlopen(request, timeout=90) as response:
                    with tempfile.NamedTemporaryFile(dir=ROOT, suffix='.part', delete=False) as f:
                        partial = Path(f.name)
                        copyfileobj(response, f, 1024*1024)
                if digest(partial) != expected:
                    print(name, 'unexpected download. Trying another source.')
                    continue
                partial.replace(target)
                print(name, 'downloaded and verified')
                return target
            except (URLError, OSError) as err:
                print(name, type(err).__name__)
            finally:
                if partial is not None:
                    partial.unlink(missing_ok=True)
        sleep(1)
    raise RuntimeError(f'Could not download {name}. See the manual download links in README.md.')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--weights-only', action='store_true')
    args = parser.parse_args()
    if not args.weights_only:
        prepare('lol.zip')
    prepare('Epoch99.pth')
