<p align="center"><img src="assets/BRISC2_banner.svg" alt="BRISC 2 feature dataset" width="100%"></p>

# BRISC 2027 feature dataset

A reproducible descriptor extension of the public BRISC 2025 brain tumor MRI dataset. This repository brings together the curated measurement tables, duplicate-handling pipeline, feature extraction code, validation records and a manuscript framework for a Data Descriptor.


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

The physician assessment was conducted by Reza Barati (School of Medicine, Iran University of Medical Sciences, Tehran, Iran). R.B. provided clinical expertise and conducted the physician assessment of the descriptor outputs. The assessment covered 450 descriptor-family entries across 50 images and nine descriptor families, with 422 entries approved and 28 rejected. The reported assessment date was 10 October 2026. The aggregate results are documented in the [review summary](clinical_review/review_summary.json). No individual decision files or independent-reader design were available. Accordingly, inter-rater agreement and diagnostic accuracy were not assessed or inferred.

## Repository map

```text
pipeline/          Runnable duplicate and descriptor extraction code
data/              Final 18- and 72-measurement sharing tables
captions/          Paired English captions, comparison and generation code
metadata/          Definitions, source pairing audit and frozen training folds
validation/        Numerical and perturbation records
benchmarks/        Six input/classifier conditions and paired comparisons
clinical_review/   Aggregate review documentation
provenance/        Source repository license evidence
release/           Final BRISC 2 deliverables, key outputs and value-added resources
reproducibility/   Frozen experiment snapshot
figures/           Cohort, image-mask examples and utility comparison
```

## Source and rights

This is a derived descriptor dataset based on the original BRISC MRI images and tumor masks, not a newly acquired clinical cohort. Please cite the following resources when using this repository or its derived data:

1. **Original BRISC article**

   Fateh, A., Rezvani, Y., Moayedi, S., et al. *BRISC: Annotated Dataset for Brain Tumor Segmentation and Classification*. Scientific Data 13, 361 (2026).

   [https://doi.org/10.1038/s41597-026-06753-y](https://doi.org/10.1038/s41597-026-06753-y)

2. **BRISC 2027 dataset**

   *BRISC 2027: A Quantitative Descriptor Dataset for Brain Tumor Analysis Using MRI.*

   [https://doi.org/10.34740/kaggle/ds/13586103](https://doi.org/10.34740/kaggle/ds/13586103)

3. **Original BRISC 2025 dataset (Kaggle)**

   *BRISC 2025: Annotated Dataset for Brain Tumor Image Segmentation and Classification.*

   [https://doi.org/10.34740/kaggle/ds/7632487](https://doi.org/10.34740/kaggle/ds/7632487)

4. **Original BRISC 2025 dataset (Figshare)**

   *BRISC: Annotated Dataset for Brain Tumor Segmentation and Classification.*

   [https://doi.org/10.6084/m9.figshare.30533120.v1](https://doi.org/10.6084/m9.figshare.30533120.v1)

   The original BRISC 2025 images and masks can also be downloaded from this Figshare repository.

The original BRISC source repository specifies the **Creative Commons Attribution 4.0 International (CC BY 4.0)** license. The original article and Figshare dataset record also specify CC BY 4.0. Please provide appropriate attribution and indicate any modifications when using the original resources.

The source manifest matches the local source manifest, and all 15,586 source files were verified against it. Original images and masks were not edited. New measurements, curation decisions and validation outputs are the changes introduced by this project. See [source license evidence](provenance/source_license_verification.json).

No separate software or data license has been assigned on behalf of the authors for the newly derived project outputs. Private repository access is a working arrangement; it does not replace a persistent data deposit or reviewer access for journal submission.
