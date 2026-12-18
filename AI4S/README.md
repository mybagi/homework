# AI for science in computational biology and bioinformatics

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mybagi/homework/blob/main/AI4S/notebooks/AI4S_quickstart.ipynb)

This companion to the AI4S review examines how the choice of task, baseline and unit of comparison changes the interpretation of a model's accuracy. The scripts use public coordinates and benchmark scores to reproduce six four-panel figures and check the calculations in Tables 10 and 13. All analyses run on a CPU.

![Calmodulin structure, pairwise distances, distances within and across lobes, and sequence separation versus spatial distance](assets/fig1.png)

**Figure 1.** Calmodulin in its crystallographic conformation (PDB 1CLL). Residues 40 positions apart in the sequence span distances from 6.8 to 50.7 Å in this structure. [Coordinates, methods and sources](data/STRUCTURE.md)

## Run the notebook

Open the [Colab notebook](https://colab.research.google.com/github/mybagi/homework/blob/main/AI4S/notebooks/AI4S_quickstart.ipynb), select a CPU runtime and choose **Runtime → Run all**. The notebook retrieves the project, installs dependencies and downloads two workbooks from the publishers. It verifies their SHA-256 checksums before extracting the scores.

The final cell checks the archive and prints `AI4S_NOTEBOOK_OK`. Set `DOWNLOAD` to `True` in that cell to save the ZIP file from Colab. No model weights, Google Drive mount or personal data are required.

## Run locally

Use a fresh Python environment. From a directory outside the repository, run

```sh
git clone --depth 1 https://github.com/mybagi/homework.git
cd homework/AI4S
python -m pip install -r requirements.txt
python src/reproduce.py
```

The first run needs internet access. For offline use, follow the [workbook preparation instructions](data/SOURCES.md). Subsequent runs reuse the compact tables in `data/`. To download the source files again, run `python src/reproduce.py --refresh-data`.

## Project structure

```text
AI4S/
├── assets/         Figure 1 preview and calmodulin ribbon image
├── bibliography/   BibTeX records, citation style and build script
├── data/           Structural coordinates, variant scores and source notes
├── notebooks/      AI4S_quickstart.ipynb
├── src/            Data preparation, checks and plotting scripts
└── requirements.txt
```

## What the scripts check

| Review item | Comparison | Script |
| --- | --- | --- |
| Figures 1–2 | Distances between 144 residues in chain A of 1CLL, alongside published estimates of structural error and confidence | [structures.py](src/structures.py) |
| Figure 3 | Task-specific ranks for the 11 model configurations evaluated on both pathogenicity and expression-associated variants | [genome.py](src/genome.py) |
| Figure 4 and Table 10 | Three components of each cell-type preservation score and the effect of using different baselines | [cell.py](src/cell.py) |
| Figure 5 | Pairwise comparisons across 1,000 genes and rankings across the 997 genes with scores for all eight methods | [spatial.py](src/spatial.py) |
| Figure 6 and Table 13 | Agreement between metrics for the 40 of 45 datasets with complete results for Tangram and gimVI | [spatial.py](src/spatial.py) |

The [main script](src/reproduce.py) runs [data preparation](src/prepare_data.py), [numerical checks](src/verify.py) and figure generation. The figures use English labels and the DejaVu Sans font included with Matplotlib.

## Outputs

The archive `output/AI4S_results.zip` contains the following files.

| File | Contents |
| --- | --- |
| `checks.json` | Input hashes, sample counts, paired differences and numerical checks |
| `figures.json` | Python and package versions, figure order and file hashes |
| `figures/space.audit.json` | Per-method counts, gene ranks and comparisons across metrics |
| `figures/` | PDF, SVG, 600 dpi PNG and preview PNG for each figure |

Use the values in `checks.json` to compare numerical results across systems. Rendered files may have different hashes across environments.

## Data and references

- [Structural data](data/STRUCTURE.md) include 1CLL coordinates, published confidence estimates and instructions for the optional [PyMOL rendering](src/ribbon.py).
- Tables 5 and 6 of [Feng et al.](https://doi.org/10.1038/s41467-025-65823-8) supply the scores in [genome.csv](data/genome.csv). The paired analysis uses the intersection of the two tables.
- [Single-cell and spatial data](data/SOURCES.md) link to the original workbooks, source articles and checksums.
- [references.bib](bibliography/references.bib) contains 53 journal articles in citation order. To generate `references.bbl` and `render.json` independently of the figures, install BibTeX and run `python bibliography/compile_refs.py` from `AI4S/`.
