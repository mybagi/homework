# Single-cell and spatial transcriptomics benchmarks

The two compact workbooks supply the scores for Figures 4–6 and Tables 10 and 13 of the review. They contain published scores, ranks, method names and the identifiers needed to match observations across methods. Expression matrices, sequences and individual or patient records are excluded.

## Build the workbooks

Run these commands from the `AI4S/` directory. The preparation script requires Python 3.9 or later and openpyxl. It was tested with Python 3.11.4 and openpyxl 3.1.5.

```sh
python -m pip install openpyxl==3.1.5
python src/prepare_data.py --out data
```

The script downloads both source files from the publisher and checks their SHA-256 digests in memory before extracting scores. For an offline build, download the original workbooks linked below and save them as `originals/scores.xlsx` and `originals/sp2.xlsx`. Keep the original files separate from the output directory.

```sh
python src/prepare_data.py --input-dir originals --out data
```

Both modes require the same source versions. A checksum mismatch stops the build so you can check the download and edition. After both workbooks pass verification, the script replaces the two compact files of the same names in `data/` and leaves other files unchanged.

## Single-cell scores

Kedzierska KZ, Crawford L, Amini AP, Lu AX. [Zero-shot evaluation reveals limitations of single-cell foundation models](https://doi.org/10.1186/s13059-025-03574-x). *Genome Biology* 26, 101 (2025). [Download Additional file 1](https://static-content.springer.com/esm/art%3A10.1186%2Fs13059-025-03574-x/MediaObjects/13059_2025_3574_MOESM1_ESM.xlsx).

The article is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Separate credit lines may apply to third-party materials. The compact workbook rearranges the selected data and standardizes labels. It retains full-dataset scores and omits subsample replicates, intervals and unused conditions. When reusing these data, credit the authors, link to the source and license, and describe the changes.

The order of supplementary tables on the article page differs from the worksheet order in the file. The source worksheet `TableS6` contains the full-dataset scores. To build `scores.xlsx`, the script locates methods by the column headings in row 2 and identifies each record by the metric and dataset in the first two columns.

| Use in the review | Source metric | Coverage in the compact file |
|---|---|---|
| Figure 4, cell type preservation | `AvgBIO` | Eight methods on five datasets |
| Figure 4, batch integration | `Average batch` | Eight methods on the pancreas dataset (16k cells) |
| Table 10, component scores | `ASW`, `NMI`, `ARI` | Eight methods on two peripheral blood mononuclear cell (PBMC) datasets (12k and 95k cells) |

For each method and dataset, Table 10 reports the arithmetic mean of the published average silhouette width (ASW), normalized mutual information (NMI) and adjusted Rand index (ARI) scores. The means for scGPT human and scVI, respectively, are 0.78 and 0.74 on PBMC 12k, and 0.55 and 0.67 on PBMC 95k. All four agree with the published composite scores to two decimal places.

## Spatial transcriptomics scores

Li B, Zhang W, Guo C, et al. [Benchmarking spatial and single-cell transcriptomics integration methods for transcript distribution prediction and cell type deconvolution](https://doi.org/10.1038/s41592-022-01480-9). *Nature Methods* 19, 662–670 (2022). [Download Source Data for Figure 2](https://static-content.springer.com/esm/art%3A10.1038%2Fs41592-022-01480-9/MediaObjects/41592_2022_1480_MOESM6_ESM.xlsx).

The publisher makes the workbook available for download. The article page and workbook reviewed for this project did not specify a separate open license for the workbook. Cite the original article and check the publisher's terms before redistributing data. You can share the preparation script so readers can rebuild the tables locally from the publisher's files.

The compact `sp2.xlsx` contains two worksheets. The script matches genes across all eight methods by name, then assigns consecutive integer IDs in the order used by the first method. The same ID refers to the same gene across methods. The compact file omits the mapping back to gene names.

- **`Fig. 2c`** contains four scores for each of 1,000 genes and eight methods, with missing values retained. Higher Pearson correlation (PCC) and structural similarity (SSIM) indicate closer agreement. Lower root mean square error (RMSE) and Jensen–Shannon divergence (JS) indicate closer agreement. The first six methods each have 1,000 valid PCC values, LIGER has 999 and stPlus has 998. Figure 5 ranks the eight methods on the 997 genes with complete PCC records. The paired comparison of Tangram and gimVI uses all 1,000 genes.
- **`Fig. 2e`** contains four rank scores for each of eight methods on 45 datasets. The source already orients all scores so that higher values indicate better ranks. The script preserves `NA` and `inf`. The source attributes `NA` to prediction errors. Tangram and gimVI have complete paired scores on 40 datasets. Datasets 3, 5, 8, 34 and 45 are excluded from that comparison.

## Verification

The script reopens each output workbook and checks every value, marker and missing entry. Three spatial scores require 17 significant digits to recover their original floating-point values. The writer preserves those digits. It creates new workbooks without source comments, external links, formulas, images or author metadata. Fixed archive timestamps make repeated builds comparable.

In the verification run, online and offline builds produced byte-identical compact files. Reading the original and compact workbooks with the plotting scripts' `read_scores` functions gave identical results for both single-cell arrays, the eight spatial method names, the per-gene score array and the differences in rank scores across datasets. The component scores for Table 10 and all 360 source records for method–dataset combinations were also checked separately.

| Original workbook | SHA-256 |
|---|---|
| `scores.xlsx` | `7adee1211206c4071981a402617c293048baeeeaf415b68ecd13383678003b5e` |
| `sp2.xlsx` | `9a3453177ea6860878d9c3c750aefe660224629a46e0c726044975f4bfb47461` |
