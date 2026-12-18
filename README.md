# Brightness Recovery and Detail Preservation in Low-Light Image Enhancement

A brighter photograph can reveal objects in shadow while obscuring fine detail. This project uses paired LOL-v1 photographs to examine how luma adjustment, chroma correction, and discrete cosine transform (DCT) shrinkage affect exposure, color, and edge contrast.

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mybagi/homework/blob/main/notebooks/LowLight_quickstart.ipynb)

![Low-light input, full method, and reference for an instrument panel in sample 665 and an indoor sports venue in sample 780.](assets/fig1.png)

*The same settings reveal the chair backs behind the instrument panel (top) but make the dark blue floor much lighter than the reference (bottom).*

## Run in Colab

Connect to a CPU runtime and run steps 1–5 in order. The three example pairs are included, so the demo needs no dataset download or Google Drive mount.

1. **Set up the environment.** Load the code and install missing packages.
2. **Choose the settings.** Keep the defaults for the reported results. To disable shrinkage, clear `USE_PAPER_SETTINGS` and set `DCT_THRESHOLD` to zero.
3. **Select an image.** Start with the instrument panel (`665`), then try the tassels (`179`) or the sports venue (`780`). To process your own photo without reference scores, enter its runtime path.
4. **Compare the outputs.** Inspect the input, luma adjustment, and full method side by side. The notebook loads paired references only after enhancement.
5. **Save the results.** Enable the download option to get a ZIP file.

For the full experiment, enable the optional switches in order. Stop after step 7 for numerical results only.

| Step | Switch | Action |
|---|---|---|
| 6 | `PREPARE` | Download LOL-v1 and the Zero-DCE weights (about 347 MB in total), then verify both SHA-256 checksums. |
| 7 | `EVALUATE` | Select parameters, evaluate seven methods, compute diagnostics, and run both the quick checks and independent validation. |
| 8 | `RENDER` | Generate the summary figures, scene comparisons, and measurements for each crop. |

## Run locally

Use a Python 3.11 virtual environment and run the modules from the repository root. A CPU is sufficient.

```bash
git clone https://github.com/mybagi/homework.git
cd homework
python -m pip install -r requirements.txt
python -m src.demo --sample 665
```

The demo saves five PNG files and a score table in `demo/665/`. With the default settings, the full method yields approximately **19.97 dB PSNR** and **0.7480 SSIM** for this image. To process your own photo, run `python -m src.demo --image photo.jpg` and inspect `demo/custom/`.

### Reproduce the experiment

```bash
python -m src.prepare
python -m src.study
python -m src.diagnose
python -m src.check
```

If automatic downloads fail, use the [data and model links](#data-model-and-licenses) below. Place the original files in the repository root as `lol.zip` and `Epoch99.pth`. Leave the ZIP file intact and rerun `python -m src.prepare`.

The quick check verifies 105 PNGs and compares 35 aggregate scores with the [recorded results](assets/summary.csv). Run independent validation separately after evaluation.

```bash
python -m src.validate
```

The validator substitutes gray images for the test references and checks that all 105 predictions remain byte-for-byte identical. It independently recomputes the scores and verifies all four offset DCT grids against SciPy in double precision. It leaves the saved outputs intact.

### Generate figures and scene comparisons

```bash
python -m src.plots
python -m src.cases --root . --out cases
```

Rerunning the experiment or rendering the figures replaces files with the same names. The [figure index](assets/figures.csv) maps 35 figures to their output files. The [table index](assets/tables.csv) identifies the sources for 36 tables. For example, Figure 25 shows sample 665 in `cases/case_665.png`. Its full-image scores appear in `results/detail.csv` and its crop measurements in `cases/cases.csv`.

## Results on LOL-v1

The experiment uses 485 development pairs to estimate a common target luma. Sorting the pairs by numeric ID and taking every tenth pair starting with the first gives 49 pairs for selecting the DCT threshold and chroma exponent. The [selected settings](assets/settings.csv) are fixed before evaluation on 15 held-out pairs. Zero-DCE uses the authors’ pretrained weights without further training.

The **direct scores** compare the saved 8-bit outputs with the references. PSNR uses RGB values, SSIM uses luma, and CIEDE2000 measures color difference. Each image contributes equally to the reported means.

| Method | Direct PSNR (dB) | Direct SSIM | PSNR after reference mean matching (dB) |
|---|---:|---:|---:|
| Low-light input | 7.77 | 0.1935 | 18.78 |
| Contrast-limited adaptive histogram equalization | 9.63 | 0.4350 | 17.90 |
| Fixed gamma (0.4) | 14.59 | 0.7101 | 22.25 |
| Zero-DCE | 14.86 | 0.6652 | 21.05 |
| Luma adjustment | 15.83 | 0.7417 | 19.61 |
| Luma adjustment and chroma correction | 16.38 | 0.7420 | 20.84 |
| Full method with DCT shrinkage | 16.40 | 0.7665 | 20.91 |

**Exposure affects the ranking.** The full method leads on direct PSNR. Fixed gamma leads after reference mean matching. For this diagnostic, the evaluator multiplies each RGB output by the ratio of mean reference luma to mean output luma, then clips and quantizes the result. This uses exposure information unavailable at prediction time. The saved PNGs retain the original predictions.

**Smoothing affects flat regions and edges differently.** Adding DCT shrinkage improved SSIM on 14 of 15 images. Across the test set, the mean absolute error in gradient magnitude fell by 36.4% in low-gradient regions and rose by 11.1% at strong edges. The masks use the bottom 25% and top 10% of reference gradient magnitudes, respectively.

## Repository structure

```text
homework/
├── README.md
├── requirements.txt
├── assets/                    # Examples, settings, recorded scores, and indexes
├── notebooks/
│   └── LowLight_quickstart.ipynb
└── src/
    ├── demo.py                # Single-image enhancement
    ├── prepare.py             # Downloads and checksums
    ├── study.py               # Parameter selection and paired evaluation
    ├── diagnose.py            # Regional errors and leave-one-out comparisons
    ├── check.py               # Quick checks against recorded scores
    ├── validate.py            # Independent numerical validation
    ├── plots.py               # Method and results figures
    └── cases.py               # Scene comparisons and crop measurements
```

In `results/`, `detail.csv` holds per-image scores, `summary.csv` contains method averages, `regions.csv` reports regional errors, and `paired.csv` gives paired differences and leave-one-out ranges. Crop coordinates in `cases/cases.csv` start at zero in the upper-left corner.

## Data, model, and licenses

- **LOL-v1.** Wei, Wang, Yang, and Liu introduced the dataset in [Deep Retinex Decomposition for Low-Light Enhancement](https://daooshee.github.io/BMVC2018website/). The download uses [Soumik Rakshit’s Kaggle mirror](https://www.kaggle.com/datasets/soumikrakshit/lol-dataset). The example photographs and their cropped and enhanced versions are attributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See the [dataset license](https://github.com/flyywh/SGM-Low-Light#dataset-license).
- **Zero-DCE.** The CPU implementation follows [Guo et al. (CVPR 2020)](https://li-chongyi.github.io/Proj_Zero-DCE.html) and uses the authors’ [Epoch99.pth checkpoint](https://github.com/Li-Chongyi/Zero-DCE/blob/master/Zero-DCE_code/snapshots/Epoch99.pth). The [original project](https://github.com/Li-Chongyi/Zero-DCE) limits use of its materials to noncommercial academic research. See [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
- **Evaluation protocol.** For comparisons with and without reference mean matching, see [Multinex, Supplement C.4](https://openaccess.thecvf.com/content/CVPR2026/supplemental/Brateanu_Multinex_Lightweight_Low-light_CVPR_2026_supplemental.pdf) and [CodeMTNet, Table 6](https://openaccess.thecvf.com/content/WACV2026/html/Deng_Codebook_Knowledge_with_Mamba-Transformer_For_Low-Light_Image_Enhancement_WACV_2026_paper.html).
