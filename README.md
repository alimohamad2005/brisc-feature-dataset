<p align="center"><img src="assets/BRISC2_banner.svg" alt="BRISC 2 feature dataset" width="100%"></p>

# BRISC feature dataset

A reproducible descriptor extension of the public BRISC brain tumor MRI dataset. This repository brings together the curated measurement tables, duplicate-handling pipeline, feature extraction code, validation records and a manuscript framework for a Data Descriptor.

[راهنمای فارسی](README.fa.md) · [Manuscript](manuscript/DATA_DESCRIPTOR.md) · [Column definitions](pipeline/columns.json) · [Clinical review](clinical_review/REVIEW_RECORD_FA.md) · [English captions](captions/representative-18/)

| Curated images | Training | Test | Feature families | Algorithms | 
|---:|---:|---:|---:|---:|
| 4,550 | 3,797 | 753 | 9 | 18 |

## Start with the data

- [features_18.csv](data/features_18.csv): one declared representative measurement per algorithm.
- [features_72.csv](data/features_72.csv): all registered measurements, with the image-sector category encoded numerically.
- Each table also has four metadata columns: sample ID, split, tumor label and image plane. These are not additional predictors. Use only the declared measurement columns as X and the inherited tumor label as y.
- Blank numeric cells represent undefined measurements. Fit imputation and any learned preprocessing on training data only. The sector code is categorical, not ordinal; its mapping and units are in [columns.json](pipeline/columns.json).

The 18-column summary was selected for interpretability, not by choosing high-performing test results. It is not the earlier 27-output algorithm-A benchmark.

## English captions

The [caption release](captions/representative-18/) provides two captions per retained image (9,100 total), with 4,550 each from [Gemma E4B](captions/representative-18/gemma-e4b.jsonl.gz) and [Qwen 4B](captions/representative-18/qwen-4b.jsonl.gz). Each caption covers all nine feature families using one predefined representative measurement from each of the 18 algorithms. The models produce sentence frames under a restricted grammar; the renderer inserts and verifies exact source values. Join the compressed JSON Lines files to either feature table on `sample_id`. The [comparison](captions/representative-18/comparison.json) summarizes coverage and wording. Captions supplement the numeric tables and carry no clinical interpretation.

## Run the pipeline

Use Python 3.12 or 3.13. Install from the repository root:

```bash
python -m pip install -r requirements.txt
python download_source.py
python pipeline/find_duplicates.py
python pipeline/calculate_features.py
```

The source download is the official BRISC archive and is checked against its recorded checksum. Original MRI images and masks remain hosted by their source repository; the final derived tables are tracked here. After download, the layout is:

```text
data/source/segmentation_task/
├── train/
│   ├── images/
│   └── masks/
└── test/
    ├── images/
    └── masks/
```

Both splits must be scanned together to find duplicates crossing training and test. The first script writes three folders under `work/duplicates`: equal-mask duplicates, differing-mask duplicates and the clean cohort. Only one member of an equal-mask group is retained; all differing-mask groups are excluded. The second script uses that clean cohort and writes two CSVs under `work/features`. Neither script modifies input images or generates HTML.

For a source dataset already on disk:

```bash
python pipeline/find_duplicates.py --input "/path/to/segmentation_task"
python pipeline/calculate_features.py --input "work/duplicates/03_clean"
```

## Validation and example use

The original 4,793 segmentation pairs contained 124 exact-grayscale duplicate groups: 109 with differing binary masks and 15 with matching binary masks. The retained cohort is image-unique under that criterion; it is not established as patient-independent. Threshold >127 is this project's declared mask-reading convention, not an attributed BRISC-author threshold. Direct native-pixel comparison on the duplicate groups also found identical images and differing masks in the same 109 groups.

Numerical verification covered 3,551 checks without a final failure. Perturbation analysis used 360 unique images and seven scenarios. Engineering checks establish computational behavior, not clinical diagnostic accuracy. Feature-family sensitivity and limitations are retained in [validation](validation/).

| Classifier | Features accuracy | Image appearance accuracy | Combined accuracy |
|---|---:|---:|---:|
| Gradient boosting | 95.35% | 94.95% | 97.21% |
| Random forest | 91.50% | 90.70% | 94.16% |

![Two classifier comparison](figures/two_classifiers.png)

These experiments use the same 3,797 training images, five training-only CV folds and 753 test images. Image appearance means whole-image plus supplied-mask ROI HOG/intensity representations followed by training-only PCA64. Fusion improved macro-F1 within both classifiers; descriptor-only versus image-only differences were inconclusive. Paired 95% image-bootstrap intervals are exploratory, conditional on fitted models, and not multiplicity-adjusted. The test had already been inspected, patient IDs are unavailable, and no independent external cohort was evaluated. The classification benchmarks do not use LLMs or captions.

The full frozen benchmark scripts, inputs, folds and provenance are in [reproducibility/experiment_snapshot.zip](reproducibility/experiment_snapshot.zip). Its historical protocol statements are preserved. Use the original unencoded sector value in that snapshot when reproducing the benchmarks, rather than silently substituting the encoded sharing table. A compact sharing table and a frozen experiment input are intentionally distinguished.

## Clinical review

The project owner reports that Dr رضا مسیبت and Dr مهری فراهانی, both described as subspecialists in endocrinology and oncology, reviewed 50 images and approved all nine feature families and the calculations presented. The reported review date is 10 October 2026. [The review record](clinical_review/review_summary.json) specifies the aggregate nature of this information. No individual reading logs, independent-reader design or diagnostic accuracy estimates are inferred.

## Repository map

```text
pipeline/          Runnable duplicate and descriptor extraction code
data/              Final 18- and 72-measurement sharing tables
captions/          Paired English captions, comparison and generation code
metadata/          Definitions, source pairing audit and frozen training folds
validation/        Numerical and perturbation records
benchmarks/        Six input/classifier conditions and paired comparisons
clinical_review/   Aggregate review documentation
manuscript/        Scientific Data manuscript framework and journal notes
provenance/        Source repository license evidence
reproducibility/   Frozen experiment snapshot
figures/           Cohort, image-mask examples and utility comparison
```

## Source and rights

This is a derived descriptor dataset, not a newly acquired clinical cohort. Cite Fateh et al., *BRISC: Annotated Dataset for Brain Tumor Segmentation and Classification*, Scientific Data 13, 361 (2026), [doi:10.1038/s41597-026-06753-y](https://doi.org/10.1038/s41597-026-06753-y), and the [source dataset version](https://doi.org/10.6084/m9.figshare.30533120.v1).

The source repository states [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Its manifest matches the local source manifest, and all 15,586 source files were verified against it. New measurements, curation decisions and validation outputs are the changes made by this project; original images and masks were not edited. See [source license evidence](provenance/source_license_verification.json). No new software/data license has been assigned on behalf of the authors. Private repository access is a working arrangement; it does not replace a persistent data deposit or reviewer access for journal submission.
