<p align="center"><img src="assets/BRISC2_banner.svg" alt="BRISC 2 feature dataset" width="100%"></p>

# BRISC 2: A Quantitative Descriptor Dataset for Brain Tumor Analysis Using Magnetic Resonance Imaging

BRISC 2 is an image-level quantitative descriptor resource derived from contrast-enhanced T1-weighted brain MRI scans and tumor masks. It provides reproducible, two-dimensional, pixel-based measurements across nine descriptor families and 18 algorithms. The public data release is hosted on Kaggle as [**BRISC 2027**](https://www.kaggle.com/datasets/briscdataset/brisc2027).

| Curated image–mask pairs | Training | Test | Descriptor families | Algorithms | Full outputs | Compact outputs |
|---:|---:|---:|---:|---:|---:|---:|
| 4,550 | 3,797 | 753 | 9 | 18 | 72 | 18 |

## Data release

The five final data files are provided in [`release/`](release/). Use the CSV files as the primary source of quantitative measurements.

| File | Contents | Purpose |
|---|---|---|
| [`brisc2027_descriptors_full_72.csv`](release/brisc2027_descriptors_full_72.csv) | 4,550 rows; 76 columns | All 72 descriptor outputs and four metadata fields. |
| [`brisc2027_descriptors_compact_18.csv`](release/brisc2027_descriptors_compact_18.csv) | 4,550 rows; 22 columns | 18 predefined representative outputs, one per algorithm, and the same four metadata fields. |
| [`brisc2027_descriptor_dictionary.json`](release/brisc2027_descriptor_dictionary.json) | Definitions and metadata for 72 outputs | Documents descriptor families, algorithms, output columns, units, calculation details, limitations, and missing-value rules. |
| [`brisc2027_descriptor_summaries_gemma-e4b.jsonl`](release/brisc2027_descriptor_summaries_gemma-e4b.jsonl) | 4,550 JSONL records | One image-linked English descriptor summary per retained image, generated using Gemma E4B. |
| [`brisc2027_descriptor_summaries_qwen-4b.jsonl`](release/brisc2027_descriptor_summaries_qwen-4b.jsonl) | 4,550 JSONL records | One image-linked English descriptor summary per retained image, generated using Qwen 4B. |

The two JSONL files contain **9,100 summaries in total**, with one summary from each model for every retained image. Each line is an independent JSON record. The `sample_id` field links each summary to the corresponding CSV record. The `descriptor_summary` field contains the rendered text; `model_text` preserves the constrained sentence frame, and `provenance` records model and generation information.

The summaries express the same 18 predefined representative measurements included in the compact CSV. They are optional textual representations of existing measurements, not additional descriptors, annotations, or clinical interpretations. The models do not add or alter the numeric values: a deterministic rendering step inserts and checks the source measurements.

### Loading the released files

```python
import pandas as pd

full = pd.read_csv("release/brisc2027_descriptors_full_72.csv")
compact = pd.read_csv("release/brisc2027_descriptors_compact_18.csv")
gemma = pd.read_json(
    "release/brisc2027_descriptor_summaries_gemma-e4b.jsonl",
    lines=True,
)
qwen = pd.read_json(
    "release/brisc2027_descriptor_summaries_qwen-4b.jsonl",
    lines=True,
)

# Example: attach Gemma summaries to the full descriptor table
full_with_summaries = full.merge(
    gemma[["sample_id", "descriptor_summary"]],
    on="sample_id",
    how="left",
)
```

## Descriptor families

The 18 algorithms comprise paired basic (A) and complementary (B) implementations for nine families:

| Code | Descriptor family |
|---|---|
| F02 | Image-space location |
| F03 | Two-dimensional size |
| F04 | Shape |
| F05 | Boundary characteristics |
| F06 | Intensity and texture |
| F07 | Internal architecture proxies |
| F08 | Relative T1 intensity |
| F12 | Postcontrast appearance |
| F19 | Slice components and distance peaks |

The 18-output compact table contains one predefined representative measurement per algorithm. The representatives were defined for interpretability and were not selected using test-set performance. The classification benchmarks described below use the **72-output full representation**, not the compact 18-output table.

## Data interpretation

Both CSV files contain four metadata columns: `sample_id`, `split`, `tumor_label`, and `plane_label`. These fields identify and organize records; they are not descriptor predictors. For classification, use the descriptor columns as `X` and `tumor_label` as `y`.

- The full table has 72 descriptor outputs: 71 numerical outputs and one categorical output, `F02_A_sector_code`.
- Treat `F02_A_sector_code` as a nominal category (UL=0, UR=1, DL=2, DR=3), not as an ordinal or continuous measurement.
- Empty numeric cells indicate undefined or non-computable measurements, not zero. Fit imputation and other learned preprocessing on training data only.
- Measurements are two-dimensional and pixel-based. They are not physical dimensions, three-dimensional volumes, anatomical labels, or diagnostic findings.
- Relative T1 intensity and postcontrast appearance are calculated from the available image. They do not establish enhancement relative to a paired precontrast scan.

## Data curation

The source segmentation resource contained 4,793 image–mask pairs. Exact-image auditing identified 124 duplicate groups: 109 groups contained identical grayscale images with differing masks, and all 228 pairs in those groups were excluded. In 15 groups, both the images and masks were identical; one pair per group was retained and 15 redundant copies were removed. The resulting cohort contains 4,550 image-unique pairs: 3,797 training and 753 test images.

Mask values greater than 127 were treated as foreground for this project. This is the declared mask-reading convention used in this work, not a threshold attributed to the original BRISC annotation protocol. Image-level uniqueness was established under the exact-pixel criterion; patient-level independence was not established because patient identifiers are unavailable.

## Reproduce the extraction pipeline

Use Python 3.12 or 3.13. Install the dependencies from the repository root:

```bash
python -m pip install -r requirements.txt
python download_source.py
python pipeline/find_duplicates.py
python pipeline/calculate_features.py
```

The existing code filenames and entry points are unchanged. The downloader retrieves the configured source archive and checks it against its recorded checksum. The source layout after download is:

```text
data/source/segmentation_task/
├── train/
│   ├── images/
│   └── masks/
└── test/
    ├── images/
    └── masks/
```

Both splits must be scanned together to detect duplicates crossing the training and test partitions. `pipeline/find_duplicates.py` writes the duplicate-audit groups and clean cohort under `work/duplicates/`. `pipeline/calculate_features.py` extracts the descriptors from the clean cohort and writes the generated tables under `work/features/`. These are working outputs; the five curated, final release files are stored separately in `release/`. The scripts do not modify the input images or masks.

For a source dataset already on disk, pass its segmentation directory explicitly:

```bash
python pipeline/find_duplicates.py --input "/path/to/segmentation_task"
python pipeline/calculate_features.py --input "work/duplicates/03_clean"
```

## Technical validation

The final implementation underwent 3,551 numerical checks across the 72 outputs, with no failures in the final validation set. Perturbation experiments examined 360 images under seven controlled conditions, including mask erosion and dilation, Gaussian noise, intensity gains, and an intensity offset. These checks characterize implementation behavior and sensitivity to controlled input changes; they do not establish clinical diagnostic accuracy.

### Classification utility experiments

Three input modes were compared using gradient boosting (GB) and random forest (RF): the 72 descriptors, classical image-appearance features, and their combination. All conditions used the same 3,797 training images, five training-only cross-validation folds, and 753 test images.

| Model | Input | Accuracy (%) | Macro F1 |
|---|---|---:|---:|
| Gradient boosting | 72 descriptors | 95.35 | 0.9525 |
| Gradient boosting | Image appearance | 94.95 | 0.9456 |
| Gradient boosting | Combined | 97.21 | 0.9711 |
| Random forest | 72 descriptors | 91.50 | 0.9147 |
| Random forest | Image appearance | 90.70 | 0.9009 |
| Random forest | Combined | 94.16 | 0.9404 |

The image-appearance comparator uses handcrafted HOG and intensity features from the whole image and a mask-localized crop, followed by training-fold PCA. It is not a neural image encoder or a mask-independent workflow. The combined representation performed best under these specific experimental conditions. The test set had been examined in earlier project analyses; the comparisons are exploratory, image-level evaluations. Patient-level independence and external validation were not established. The caption summaries were not used in these classification experiments.

The frozen benchmark scripts, inputs, folds, settings, predictions, and provenance are available in [`reproducibility/experiment_snapshot.zip`](reproducibility/experiment_snapshot.zip). The compact 18-output table is a separate sharing representation and was not used in these benchmarks.

## Clinical review

Reza Barati (School of Medicine, Iran University of Medical Sciences, Tehran, Iran) provided clinical expertise and conducted the physician assessment of the descriptor outputs. The assessment covered 450 descriptor-family entries across 50 images and nine families: 422 entries were approved and 28 were rejected. The reported assessment date was 10 October 2026. Aggregate results are documented in [`clinical_review/review_summary.json`](clinical_review/review_summary.json). This review is qualitative expert feedback; it is not an assessment of diagnostic accuracy or inter-rater agreement.

## Repository map

```text
assets/             Repository banner and visual assets
pipeline/           Runnable duplicate-audit and descriptor-extraction code
data/               Downloaded source images and masks
work/               Generated duplicate-audit and extraction intermediates
release/            Final CSV, JSON dictionary, and model-specific JSONL files
captions/           Summary-generation and comparison code
metadata/           Definitions, source-pairing audit, and frozen training folds
validation/         Numerical and perturbation validation records
benchmarks/         Benchmark configurations and paired comparisons
clinical_review/   Aggregate physician-review documentation
provenance/         Source-repository license evidence
reproducibility/    Frozen benchmark experiment snapshot
figures/            Cohort, image-mask, distribution, and utility figures
```

## Citation and source data

If you use BRISC 2 or its derived measurements, cite the BRISC 2 manuscript once its publication details are available, the BRISC 2027 data release, and the original BRISC resource from which the images and masks were derived.

1. **Original BRISC article (source dataset)**  
   Fateh, A. et al. *BRISC: Annotated Dataset for Brain Tumor Segmentation and Classification*. Scientific Data 13, 361 (2026).  
   [DOI: 10.1038/s41597-026-06753-y](https://doi.org/10.1038/s41597-026-06753-y)

2. **BRISC 2027 dataset (Kaggle)**  
   *BRISC 2027: A Quantitative Descriptor Dataset for Brain Tumor Analysis Using MRI*.  
   [DOI: 10.34740/kaggle/ds/13586103](https://doi.org/10.34740/kaggle/ds/13586103)

3. **Original BRISC 2025 dataset (Kaggle)**  
   *BRISC 2025: Annotated Dataset for Brain Tumor Image Segmentation and Classification*.  
   [DOI: 10.34740/kaggle/ds/7632487](https://doi.org/10.34740/kaggle/ds/7632487)

4. **Original BRISC dataset (Figshare)**  
   [DOI: 10.6084/m9.figshare.30533120.v1](https://doi.org/10.6084/m9.figshare.30533120.v1)  
   The original BRISC 2025 images and masks can also be downloaded from this Figshare record.

The updated image files are available from the **BRISC 2027 Kaggle release** listed above. The BRISC 2025 Kaggle and Figshare records are retained as references to the original source dataset and as an alternative download route for the original images and masks.

The original BRISC source repository specifies the **Creative Commons Attribution 4.0 International (CC BY 4.0)** license. The original article and Figshare record also identify CC BY 4.0. Please provide attribution and indicate modifications when reusing the original images and masks. The source manifest was matched against the local manifest, and all 15,586 source files were verified. Original image and mask pixel data were not edited; the project adds curation decisions, quantitative measurements, documentation, and validation outputs. See [`provenance/source_license_verification.json`](provenance/source_license_verification.json).

No separate software or data license is assigned here on behalf of the authors for the derived project outputs. Consult the linked source records for the terms that apply to the original data.
