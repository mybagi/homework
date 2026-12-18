# Reproduce the protein structure figures

Run the following commands from `AI4S/`. The script resolves its default paths relative to its own location. With the dependencies installed, it can build Figures 1 and 2 offline from the included coordinates, transparent ribbon image and published statistics.

## Build and export

The plotting script uses NumPy, SciPy, Matplotlib and Pillow and was tested with Python 3.11.

```bash
python -m pip install numpy scipy matplotlib pillow
python src/structures.py
```

Use this equivalent command to specify the default paths explicitly.

```bash
python src/structures.py --pdb data/calmodulin.pdb --ribbon assets/ribbon.png --out output/figures
```

In `output/figures/`, `cam` identifies the calmodulin structure and distance plots, and `conf` identifies the prediction error and confidence plots. Each figure measures 6.08 × 4.80 inches. The script exports a PDF, an SVG, a 600 dpi PNG and a 950-pixel-wide PNG preview. The PDF and SVG retain vector text and statistical graphics, with the crystal structure rendering and distance matrix embedded as raster images.

The script uses DejaVu Sans, which ships with Matplotlib. SVG viewers that substitute another font may change label widths and spacing.

## Figure 1. Calmodulin geometry

The coordinates come from [PDB 1CLL](https://www.rcsb.org/structure/1CLL), described by [Chattopadhyaya et al. (1992)](https://doi.org/10.1016/0022-2836(92)90324-D). Use `--pdb` to point to a local copy of this entry in PDB format. The residue ranges, regions and expected counts are specific to 1CLL.

- **a. Crystal structure.** The script displays the transparent ribbon rendering in `assets/ribbon.png`.
- **b. Distance matrix.** Each entry gives the Euclidean distance in ångströms (Å) between two Cα atoms. The matrix covers 144 residues in chain A, positions 4–147. White lines mark the boundaries of the central helix at residues 65 and 92.
- **c. Distances within and between lobes.** Each distinct pair is counted once, excluding self-pairs. Residues 4–64 give 1,830 pairs within the N-terminal lobe, residues 93–147 give 1,485 within the C-terminal lobe, and 3,355 pairs span the two lobes. Their median distances are 15.8, 14.2 and 43.8 Å, respectively. The violin outlines use a Gaussian kernel with a bandwidth of 1 Å. Each curve is restricted to its observed range and scaled to the same maximum width. Dots mark medians and thick lines span the interquartile ranges.
- **d. Sequence separation and spatial distance.** The histogram covers all 10,296 pairs, including those involving the central helix. Each bin spans three residue-number differences and 2 Å. Color encodes counts on a logarithmic scale. Among the 104 pairs separated by 40 sequence positions, distances range from approximately 6.83 to 50.74 Å.

## Figure 2. Published prediction errors and confidence scores

The `conf` function in `structures.py` plots published summary statistics directly. It requires no model downloads or prediction runs.

- **a. Domain accuracy.** [Jumper et al. (2021), Figure 1a](https://doi.org/10.1038/s41586-021-03819-2) report the Cα root mean square deviation at 95% residue coverage for 87 CASP14 domains. Points mark the medians. Error bars show the authors' 95% confidence intervals from 10,000 bootstrap resamples.
- **b. Residues by confidence level.** [Tunyasuvunakool et al. (2021)](https://doi.org/10.1038/s41586-021-03828-1) report confident or very confident predictions for 58% of human proteome residues, including 36% of all residues in the highest confidence group. The rounded values imply shares of 36%, 22% and 42% for the three groups in descending confidence order. For the crystal structure sample, [Terwilliger et al. (2024)](https://doi.org/10.1038/s41592-023-02087-4) report four shares of 86%, 10%, 2% and 2%. Combining the two middle groups gives 86%, 12% and 2%.
- **c and d. Residue errors.** Table 1 of Terwilliger et al. supplies the median coordinate deviation (c) and the fraction of residues with a deviation above 2 Å (d) in each local confidence group.

## Optional ribbon rendering

To regenerate Figure 1a, run the first command in a PyMOL environment that provides `pymol2`. Run the second in the standard plotting environment. The bundled image in `assets/` remains unchanged.

```bash
python src/ribbon.py --pdb data/calmodulin.pdb --out output/figures/ribbon.png
python src/structures.py --ribbon output/figures/ribbon.png
```

The transparent PNG measures 2,900 × 1,730 pixels. Its appearance may vary with the PyMOL version and rendering environment. The numerical panels always use the original coordinates and published statistics.
