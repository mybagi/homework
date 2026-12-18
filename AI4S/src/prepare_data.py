"""Rebuild two compact score tables from the publisher's source data.

Run as python src/prepare_data.py [--input-dir originals] [--out data].
Requires Python 3.9+ and openpyxl. No data are uploaded.
"""
import argparse
from datetime import datetime
from hashlib import sha256
from io import BytesIO
from math import isfinite
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter

HERE = Path(__file__).resolve().parent
DEFAULT_OUT = (HERE.parent if HERE.name == "src" else HERE) / "data"
SOURCES = {
    "scores.xlsx": (
        "https://static-content.springer.com/esm/art%3A10.1186%2Fs13059-025-03574-x/"
        "MediaObjects/13059_2025_3574_MOESM1_ESM.xlsx",
        "7adee1211206c4071981a402617c293048baeeeaf415b68ecd13383678003b5e",
    ),
    "sp2.xlsx": (
        "https://static-content.springer.com/esm/art%3A10.1038%2Fs41592-022-01480-9/"
        "MediaObjects/41592_2022_1480_MOESM6_ESM.xlsx",
        "9a3453177ea6860878d9c3c750aefe660224629a46e0c726044975f4bfb47461",
    ),
}
METHODS = ("HVG", "Harmony", "scVI", "scGPT random", "scGPT kidney",
           "scGPT blood", "scGPT human", "Geneformer")
SETS = ("Pancreas (16k)", "PBMC (12k)", "PBMC (95k)", "Immune (330k)",
        "Tabula Sapiens (483k)")
METRICS = ("PCC", "SSIM", "RMSE", "JS")
TOOLS = ("Tangram", "gimVI", "SpaGE", "Seurat", "SpaOTsc", "novoSpaRc", "LIGER", "stPlus")


def original(name, directory):
    url, expected = SOURCES[name]
    if directory:
        raw = (directory / name).read_bytes()
    else:
        try:
            with urlopen(Request(url, headers={"User-Agent": "ScientificScoreReproduction/1.0"}),
                         timeout=60) as response:
                raw = response.read()
        except OSError as exc:
            raise RuntimeError(
                f"Download failed for {name}. Save the two original files locally "
                f"and retry with --input-dir. Source: {url}") from exc
    digest = sha256(raw).hexdigest()
    if digest != expected:
        raise ValueError(f"{name} differs from the original source. Check the download "
                         f"and edition before proceeding. Got SHA-256 {digest}.")
    print(name, digest)
    return load_workbook(BytesIO(raw), data_only=True, read_only=True, keep_links=False)


def number(x):
    if type(x) not in (float, int) or not isfinite(x):
        raise ValueError("Expected a finite published score.")
    return x


def cell_rows(book):
    rows = list(book["TableS6"].values)
    cols = [rows[1].index(k) for k in METHODS]
    out = [("Full-cell scores | 10.1186/s13059-025-03574-x",),
           ("Metric", "Dataset", *METHODS)]
    for r in rows[2:]:
        if r[0]:
            metric = r[0]
        dataset = r[1]
        if metric == "AvgBIO" and dataset in SETS:
            pass
        elif metric == "Average batch" and dataset == SETS[0]:
            pass
        elif metric in ("ASW", "NMI", "ARI") and dataset in SETS[1:3]:
            pass
        else:
            continue
        values = [number(r[i]) for i in cols]
        if min(values) < 0 or max(values) > 1:
            raise ValueError("Cell score out of bounds.")
        out.append((metric, dataset, *values))
    pairs = {(r[0], r[1]) for r in out[2:]}
    if len(pairs) != 12 or len(out) != 14:
        raise ValueError("Expected 12 unique metric-dataset pairs.")
    return {"TableS6": out}


def spatial_rows(book):
    t = list(book["Fig. 2c"].values)
    if tuple(t[0][::6]) != TOOLS or any(t[1][j+1:j+5] != METRICS for j in range(0,48,6)):
        raise ValueError("Unexpected score columns in Fig. 2c.")
    ids = [row[0] for row in t[2:]]
    if len(ids) != 1000 or len(set(ids)) != 1000 or None in ids:
        raise ValueError("Fig. 2c requires 1,000 distinct identifiers.")
    blocks = []
    for j in range(0, 48, 6):
        block = {row[j]: row[j+1:j+5] for row in t[2:]}
        if set(block) != set(ids):
            raise ValueError("Identifier mismatch among methods.")
        blocks.append(block)
    # Replace all molecular identifiers by consecutive integer keys, retaining pairs.
    genes = [tuple(t[0][:47]), tuple(t[1][:47])]
    for i, symbol in enumerate(ids, 1):
        line = []
        for block in blocks:
            line.append(i)
            line.extend(None if v is None else number(v) for v in block[symbol])
            line.append(None)
        genes.append(tuple(line[:-1]))
    available = [sum(row[j+1] is not None for row in genes[2:]) for j in range(0,48,6)]
    common = sum(all(x is not None for x in row[1::6]) for row in genes[2:])
    if available != [1000]*6 + [999, 998] or common != 997:
        raise ValueError("Unexpected PCC coverage.")
    rows = list(book["Fig. 2e"].values)
    if rows[1][1:5] != METRICS:
        raise ValueError("Unexpected rank columns in Fig. 2e.")
    scores = {(row[5], row[0]): row[1:5] for row in rows[2:]}
    if len(scores) != 360 or len(rows) != 362:
        raise ValueError("Expected 45 datasets times 8 methods.")
    ranks = [("Rank scores | 10.1038/s41592-022-01480-9",),
             ("Method", *METRICS, "DataSet")]
    for i in range(1, 46):
        name = "Data" + str(i)
        for method in TOOLS:
            values = [v if v in ("NA", "inf") else number(v) for v in scores[name, method]]
            ranks.append((method, *values, name))
    return {"Fig. 2c": genes, "Fig. 2e": ranks}


def save_values(tables, path):
    """Create fresh workbooks. Preserve IEEE-754 readback and normalize timestamps."""
    fresh = Workbook()
    fresh.remove(fresh.active)
    fresh.properties.creator = None
    fresh.properties.lastModifiedBy = None
    fresh.properties.created = datetime(2000, 1, 1)
    repairs = {}
    for i, (name, rows) in enumerate(tables.items(), 1):
        sheet = fresh.create_sheet(name)
        sheet.freeze_panes = "C3" if name == "TableS6" else "B3"
        for col in range(1, len(rows[1])+1):
            width = 15 if name != "TableS6" or col != 2 else 26
            sheet.column_dimensions[get_column_letter(col)].width = width
        needs = {}
        for r, row in enumerate(rows, 1):
            sheet.append(row)
            for col, value in enumerate(row, 1):
                # openpyxl serializes floats to 16 significant digits. A small
                # number of source scores need a 17th digit for exact round-trip.
                if isinstance(value, float) and float(format(value, ".16g")) != value:
                    needs[f"{get_column_letter(col)}{r}"] = repr(value)
        repairs[f"xl/worksheets/sheet{i}.xml"] = needs
    buf = BytesIO()
    fresh.save(buf)
    with ZipFile(buf) as src, ZipFile(path, "w", compression=ZIP_DEFLATED) as dst:
        for entry in sorted(src.namelist()):
            data = src.read(entry)
            if entry == "docProps/core.xml":
                data = re.sub(rb"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z",
                              b"2000-01-01T00:00:00Z", data)
            for cell, exact in repairs.get(entry, {}).items():
                pattern = rb'(<c r="' + cell.encode() + rb'"[^>]*><v>)[^<]+(</v>)'
                data = re.sub(pattern, lambda m: m[1] + exact.encode() + m[2], data)
            dst.writestr(ZipInfo(entry, date_time=(2000,1,1,0,0,0)), data,
                         compress_type=ZIP_DEFLATED)
    verify(path, tables)


def verify(path, tables):
    # Compare every emitted value and missing entry with the original projection.
    book = load_workbook(path, data_only=False, read_only=True, keep_links=False)
    try:
        if book.sheetnames != list(tables):
            raise ValueError("Unexpected worksheet.")
        for name, expected in tables.items():
            actual = list(book[name].values)
            width = len(expected[1])
            if actual != [tuple(row)+(None,)*(width-len(row)) for row in expected]:
                raise ValueError(f"Readback mismatch in {name}.")
    finally:
        book.close()
    with ZipFile(path) as z:
        for name in z.namelist():
            if "externalLinks/" in name or "comments" in name or "xl/media/" in name:
                raise ValueError(f"Unexpected file in workbook: {name}")
            payload = z.read(name)
            if b'TargetMode="External"' in payload or re.search(rb"<f(?:\s|>)", payload):
                raise ValueError(f"Formula or external relationship in {name}.")
    print(path.name, "cell-level readback passed", sha256(path.read_bytes()).hexdigest())


def main(input_dir, out):
    out.mkdir(parents=True, exist_ok=True)
    if input_dir and any((input_dir / name).resolve() == (out / name).resolve() for name in SOURCES):
        raise ValueError("Use a different output path to preserve the original inputs.")
    for name, (_, original_hash) in SOURCES.items():
        dest = out / name
        if dest.exists() and sha256(dest.read_bytes()).hexdigest() == original_hash:
            raise ValueError("Select a separate output directory to preserve original files.")
    with TemporaryDirectory(dir=out) as stage:
        for name, select in (("scores.xlsx", cell_rows), ("sp2.xlsx", spatial_rows)):
            book = original(name, input_dir)
            try:
                output_rows = select(book)
            finally:
                book.close()
            save_values(output_rows, Path(stage) / name)
        for name in SOURCES:
            (Path(stage) / name).replace(out / name)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--input-dir", type=Path, help="Offline directory with original scores.xlsx and sp2.xlsx")
    cli.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Directory for compact score tables")
    opt = cli.parse_args()
    main(opt.input_dir, opt.out)
