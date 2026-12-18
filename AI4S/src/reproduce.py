"""CPU entry point. Recompute the numerical checks, build the plates, and zip the results."""
import argparse
import hashlib
from importlib import metadata
import json
from pathlib import Path
import platform
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ("cam", "conf", "ranks", "cell", "space", "paired")


def run(script, *args):
    subprocess.run([sys.executable, str(ROOT / "src" / script), *map(str, args)],
                   cwd=ROOT, check=True)


def prepare(refresh=False):
    targets = [ROOT / "data" / name for name in ("scores.xlsx", "sp2.xlsx")]
    if refresh or not all(p.is_file() for p in targets):
        run("prepare_data.py", "--out", ROOT / "data")


def build(out):
    figures = out / "figures"
    figures.mkdir(exist_ok=True, parents=True)
    for script in ("structures.py", "genome.py", "cell.py", "spatial.py"):
        run(script, "--out", figures)
    report = {}
    for name in FIGURES:
        for suffix in (".png", ".pdf", ".svg", "_view.png"):
            path = figures / (name + suffix)
            if not path.is_file() or path.stat().st_size < 1000:
                raise ValueError(f"Missing or empty figure: {path.name}")
            report[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    versions = {dist: metadata.version(dist)
                for dist in ("matplotlib", "openpyxl", "numpy", "pillow", "scipy")}
    manifest = {"python": platform.python_version(), "packages": versions,
                "figure_order": FIGURES, "sha256": report}
    (out / "figures.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return report


def reproduce(out, refresh=False):
    out.mkdir(exist_ok=True, parents=True)
    prepare(refresh)
    run("verify.py", "--out", out)
    report = build(out)
    archive = out / "AI4S_results.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED) as z:
        for name in ("checks.json", "figures.json", "figures/space.audit.json"):
            z.write(out / name, name)
        for item in report:
            z.write(out / "figures" / item, "figures/" + item)
    print("AI4S_OK: 6 figures, 24 panels and numerical checks.")
    return archive


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=ROOT / "output")
    cli.add_argument("--refresh-data", action="store_true")
    args = cli.parse_args()
    print(reproduce(args.out.resolve(), args.refresh_data))
