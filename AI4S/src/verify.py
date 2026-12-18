"""Recompute the numerical comparisons in the review from the four local inputs.

Run with python src/verify.py [--out output]. Requires numpy and openpyxl.
No plotting, external services, or machine-specific configuration are used.
"""

import argparse
import csv
import hashlib
import json
import math
from contextlib import closing
from pathlib import Path

import numpy as np
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
METRICS = ("PCC", "SSIM", "RMSE", "JS")
TOOLS = ("Tangram", "gimVI", "SpaGE", "Seurat", "SpaOTsc", "novoSpaRc", "LIGER", "stPlus")


def check(label, result, expected):
    """Keep numerical checks active under python -O."""
    if result != expected:
        raise ValueError(f"{label}: expected {expected!r}, got {result!r}")


def geometry(path):
    rows = [
        line
        for line in path.read_text(encoding="ascii").splitlines()
        if line.startswith("ATOM  ")
        and line[21] == "A"
        and line[12:16].strip() == "CA"
        and line[16] in " A"
    ]
    residues = np.array([int(line[22:26]) for line in rows])
    check("1CLL chain A", residues.tolist(), list(range(4, 148)))
    xyz = np.array([[float(line[k : k + 8]) for k in (30, 38, 46)] for line in rows])
    # Omit the diagonal and count unordered pairs exactly once.
    i, j = np.triu_indices(len(rows), k=1)
    dist = np.linalg.norm(xyz[j] - xyz[i], axis=1)
    check("unique C-alpha distances", int(np.isfinite(dist).sum()), 10296)
    # The central helix (65-92) is excluded only from these three lobe comparisons.
    masks = {
        "N_inside": residues[j] <= 64,
        "C_inside": residues[i] >= 93,
        "N_to_C": (residues[i] <= 64) & (residues[j] >= 93),
    }
    groups = {
        key: {"n": int(mask.sum()), "median_A": float(np.median(dist[mask]))}
        for key, mask in masks.items()
    }
    check(
        "lobe pair counts and median distances in angstroms",
        [(x["n"], round(x["median_A"], 1)) for x in groups.values()],
        [(1830, 15.8), (1485, 14.2), (3355, 43.8)],
    )
    gap = dist[residues[j] - residues[i] == 40]
    check(
        "residue number gap 40",
        (len(gap), round(float(gap.min()), 1), round(float(gap.max()), 1)),
        (104, 6.8, 50.7),
    )
    return {
        "chain": "A",
        "residues": len(rows),
        "pairs": len(dist),
        "lobes": groups,
        "gap_40": {"n": len(gap), "min_A": float(gap.min()), "max_A": float(gap.max())},
    }


def genome(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        header, *rows = csv.reader(source)
    tasks = ["Pathogenic", "eQTL", "sQTL", "paQTL", "ipaQTL"]
    check("genome columns", header, ["Model", *tasks])
    names = [r[0] for r in rows]
    values = np.array([r[1:] for r in rows], dtype=float)
    check("model configurations", (len(set(names)), values.shape), (11, (11, 5)))
    check("AUROC range", bool(((values >= 0) & (values <= 1)).all()), True)
    check("ties per task", [11 - len(set(col)) for col in values.T], [0] * 5)
    ranks = (-values).argsort(axis=0).argsort(axis=0) + 1
    expected = {
        "Sei, hidden states": [6, 3, 2, 4, 3],
        "Sei, output tracks": [5, 4, 3, 3, 4],
        "Enformer, hidden states": [3, 1, 1, 1, 1],
        "Enformer, output tracks": [4, 2, 4, 2, 2],
        "DNABERT-2": [11, 11, 5, 8, 10],
        "NT-v2": [1, 8, 10, 6, 5],
        "HyenaDNA": [9, 7, 8, 9, 11],
        "HyenaDNA-450K, long sequence": [7, 9, 9, 5, 8],
        "Caduceus-Ph": [2, 5, 7, 7, 6],
        "Caduceus-Ph, long sequence": [8, 6, 6, 10, 7],
        "GROVER": [10, 10, 11, 11, 9],
    }
    by_model = dict(zip(names, ranks.tolist()))
    check("descending AUROC ranks", by_model, expected)
    nt, hidden, output = (
        values[names.index(k)]
        for k in ("NT-v2", "Enformer, hidden states", "Enformer, output tracks")
    )
    differences = np.round(
        [nt[0] - hidden[0], hidden[1] - nt[1], hidden[1] - output[1]], 4
    ).tolist()
    check("AUROC contrasts", differences, [0.0439, 0.1653, 0.0045])
    return {
        "tasks": tasks,
        "configurations": len(names),
        "ranks": by_model,
        "AUROC": dict(zip(names, values.tolist())),
        "contrasts": dict(
            zip(
                ["NT_minus_hidden_Pathogenic", "hidden_minus_NT_eQTL", "hidden_minus_output_eQTL"],
                differences,
            )
        ),
    }


def table_s6(path):
    with closing(load_workbook(path, read_only=True, data_only=True)) as wb:
        _, fields, *rows = wb["TableS6"].values
    fields = fields[2:]
    check("Table S6 methods", len(set(fields)), 8)
    scores = {(row[0], row[1]): dict(zip(fields, row[2:])) for row in rows}
    check("Table S6 metric and dataset combinations", (len(rows), len(scores)), (12, 12))
    check(
        "Table S6 score range", all(0 <= v <= 1 for r in scores.values() for v in r.values()), True
    )
    sets = ["Pancreas (16k)", "PBMC (12k)", "PBMC (95k)", "Immune (330k)", "Tabula Sapiens (483k)"]
    human = "scGPT human"
    contrasts = {}
    for model, expected in [
        ("scGPT random", [0.27, 0.56, 0.17, 0.06, 0.12]),
        ("HVG", [-0.24, 0.15, 0.02, -0.02, -0.01]),
    ]:
        diffs = [round(scores["AvgBIO", s][human] - scores["AvgBIO", s][model], 2) for s in sets]
        check(f"scGPT human minus {model}", diffs, expected)
        contrasts[model] = {
            "human_minus_control": dict(zip(sets, diffs)),
            "human_wins": sum(x > 0 for x in diffs),
        }
    components = ("ASW", "NMI", "ARI")
    pbmc = {}
    for sample, expected in zip(
        sets[1:3], [(0.78, 0.74, [0.05, 0.04, 0.03]), (0.55, 0.67, [0.01, -0.15, -0.22])]
    ):
        # Public component scores are rounded to two decimals before averaging.
        x, y = [
            np.array([scores[m, sample][method] for m in components]) for method in [human, "scVI"]
        ]
        means = [float(x.mean()), float(y.mean())]
        delta = np.round(x - y, 2).tolist()
        check(sample, (round(means[0], 2), round(means[1], 2), delta), expected)
        check(
            f"{sample} reported averages",
            [scores["AvgBIO", sample][k] for k in (human, "scVI")],
            [round(m, 2) for m in means],
        )
        pbmc[sample] = {
            "mean_from_components": dict(zip([human, "scVI"], means)),
            "human_minus_scVI": dict(zip(components, delta)),
            "mean_difference": round(means[0] - means[1], 6),
        }
    batch = scores["Average batch", sets[0]]
    check("pancreas batch scores", [batch["scGPT random"], batch["scVI"]], [0.94, 0.86])
    return {
        "PBMC": pbmc,
        "AvgBIO": {s: scores["AvgBIO", s] for s in sets},
        "pretraining_comparisons": contrasts,
        "pancreas_batch": batch,
    }


def numeric(x):
    if x in (None, "NA", "inf"):
        return np.nan
    if type(x) not in (float, int) or not math.isfinite(x):
        raise ValueError(f"Unexpected spatial score: {x!r}")
    return x


def wins(delta, expected):
    n_a, n_b = (delta > 0).sum(axis=0).tolist(), (delta < 0).sum(axis=0).tolist()
    check("Tangram wins", n_a, expected)
    check(
        "no ties or missing scores in retained pairs",
        (np.array(n_a) + n_b).tolist(),
        [len(delta)] * 4,
    )
    return {"Tangram": dict(zip(METRICS, n_a)), "gimVI": dict(zip(METRICS, n_b))}


def gene_pairs(sheet):
    names, headers, *rows = sheet.values
    check("Fig. 2c methods", names[::6], TOOLS)
    check("Fig. 2c gene count", len(rows), 1000)
    blocks = []
    for offset in range(0, 48, 6):
        check("Fig. 2c measures", headers[offset + 1 : offset + 5], METRICS)
        block = {row[offset]: [numeric(v) for v in row[offset + 1 : offset + 5]] for row in rows}
        check("unique gene IDs", sorted(block), list(range(1, 1001)))
        blocks.append([block[i] for i in range(1, 1001)])
    raw = np.asarray(blocks, dtype=float)
    pcc = raw[:, :, 0]
    valid = np.isfinite(pcc).sum(axis=1).tolist()
    check("PCC availability", valid, [1000] * 6 + [999, 998])
    complete = pcc[:, np.isfinite(pcc).all(axis=0)]
    check("genes with all eight PCCs", complete.shape, (8, 997))
    check("gene ranking ties", bool((np.diff(np.sort(complete, axis=0), axis=0) == 0).any()), False)
    rank = (-complete).argsort(axis=0).argsort(axis=0) + 1
    first = (rank == 1).sum(axis=1).tolist()
    top3 = (rank <= 3).sum(axis=1).tolist()
    check("PCC first", first, [477, 307, 137, 50, 8, 12, 6, 0])
    check("PCC top three", top3, [870, 821, 901, 204, 67, 57, 60, 11])
    # Raw PCC and SSIM are maximized, RMSE and JS are minimized.
    delta = (raw[0] - raw[1]) * [1, 1, -1, -1]
    better = wins(delta, [598, 555, 598, 645])
    d = delta[:, 0]
    medians = np.nanmedian(pcc, axis=1)
    diff = float(medians[0] - medians[1])
    midpoint = float(np.median(d))
    check(
        "PCC medians and differences",
        np.round([*medians[:2], diff, midpoint], 3).tolist(),
        [0.568, 0.552, 0.017, 0.006],
    )
    thresholds = {}
    for t, expected in [
        (0, (598, 402, 0)),
        (0.01, (445, 286, 269)),
        (0.02, (325, 205, 470)),
        (0.05, (178, 106, 716)),
        (0.10, (95, 41, 864)),
        (0.20, (50, 9, 941)),
    ]:
        counts = (int((d > t).sum()), int((d < -t).sum()), int((np.abs(d) <= t).sum()))
        check(f"PCC margin {t:.2f}", counts, expected)
        thresholds[f"{t:.2f}"] = dict(
            zip(["Tangram_above", "gimVI_above", "within_inclusive"], counts)
        )
    return {
        "n_genes": len(d),
        "wins": better,
        "PCC_n": dict(zip(TOOLS, valid)),
        "PCC_median": dict(zip(TOOLS, medians.tolist())),
        "all_methods_complete_n": complete.shape[1],
        "rank_first": dict(zip(TOOLS, first)),
        "rank_top3": dict(zip(TOOLS, top3)),
        "PCC_difference_of_medians": diff,
        "PCC_median_paired_difference": midpoint,
        "PCC_thresholds": thresholds,
    }


def dataset_pairs(sheet):
    _, header, *rows = sheet.values
    check("Fig. 2e columns", header, ("Method", *METRICS, "DataSet"))
    data = {(r[5], r[0]): [numeric(v) for v in r[1:5]] for r in rows}
    check("unique dataset and method pairs", (len(rows), len(data)), (360, 360))
    pairs = np.array([[data[f"Data{i}", method] for method in TOOLS] for i in range(1, 46)])
    # The rank scores in this sheet already run from worse to better for all four measures.
    valid = np.isfinite(pairs[:, :2, :]).all(axis=(1, 2))
    skipped = (np.flatnonzero(~valid) + 1).tolist()
    check("excluded datasets", skipped, [3, 5, 8, 34, 45])
    delta = pairs[valid, 0] - pairs[valid, 1]
    check("complete datasets for Tangram and gimVI", len(delta), 40)
    better = wins(delta, [39, 32, 39, 38])
    # Rows and columns follow the method order Tangram, gimVI.
    agreement = np.zeros((2, 2), dtype=int)
    np.add.at(agreement, ((delta[:, 0] < 0).astype(int), (delta[:, 1] < 0).astype(int)), 1)
    check("joint PCC and SSIM winners", agreement.tolist(), [[32, 7], [0, 1]])
    return {
        "n_datasets": len(pairs),
        "complete_Tangram_gimVI": len(delta),
        "excluded_dataset_numbers": skipped,
        "wins": better,
        "agreement_method_order": TOOLS[:2],
        "rows_PCC_cols_SSIM": agreement.tolist(),
    }


def verify(data):
    names = ["calmodulin.pdb", "genome.csv", "scores.xlsx", "sp2.xlsx"]
    digests = {name: hashlib.sha256((data / name).read_bytes()).hexdigest() for name in names}
    results = {
        "sha256": digests,
        "1CLL": geometry(data / names[0]),
        "genome": genome(data / names[1]),
        "TableS6": table_s6(data / names[2]),
    }
    with closing(load_workbook(data / names[3], read_only=True, data_only=True)) as wb:
        results["Fig2c"] = gene_pairs(wb["Fig. 2c"])
        results["Fig2e"] = dataset_pairs(wb["Fig. 2e"])
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=ROOT / "output", help="Directory for checks.json"
    )
    out = parser.parse_args().out
    report = verify(DATA)
    payload = json.dumps(report, indent=2, allow_nan=False, ensure_ascii=False)
    out.mkdir(parents=True, exist_ok=True)
    (out / "checks.json").write_text(payload + "\n", encoding="utf-8")
    print(
        "1CLL lobe medians (A):",
        {k: round(v["median_A"], 1) for k, v in report["1CLL"]["lobes"].items()},
    )
    print(
        "Pathogenic/eQTL ranks among 11 configurations:",
        {m: report["genome"]["ranks"][m][:2] for m in ("NT-v2", "Enformer, hidden states")},
    )
    for name, p in report["TableS6"]["PBMC"].items():
        print(
            name,
            "ASW/NMI/ARI means:",
            {m: round(v, 3) for m, v in p["mean_from_components"].items()},
        )
    print(
        "scGPT human wins in five comparisons per baseline:",
        {k: v["human_wins"] for k, v in report["TableS6"]["pretraining_comparisons"].items()},
    )
    for key, count in [("Fig2c", "n_genes"), ("Fig2e", "complete_Tangram_gimVI")]:
        print(key, f"(n={report[key][count]}) wins:", report[key]["wins"])
    print("PCC margin 0.05:", report["Fig2c"]["PCC_thresholds"]["0.05"])
    print("Complete datasets for the two methods: 40 of 45. All checks passed. Wrote checks.json.")


if __name__ == "__main__":
    main()
