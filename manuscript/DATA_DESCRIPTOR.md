# A reproducible descriptor dataset for contrast enhanced brain tumor magnetic resonance images

[Author names, affiliations and corresponding author]

## Abstract

Quantitative reuse of brain tumor magnetic resonance images benefits from reproducible measurements linked to transparent image and mask quality checks. We describe a descriptor extension of the public BRISC dataset, derived from two-dimensional contrast-enhanced T1-weighted images and their supplied tumor masks. The curated dataset contains 4,550 image-unique slices representing glioma, meningioma and pituitary tumors. Nine descriptor families are implemented through 18 algorithms, yielding 72 registered measurements. An additional sharing table provides one representative measurement per algorithm. The release includes column definitions, source-pair provenance, duplicate and mask-disagreement records, numerical implementation checks, perturbation measurements and reproducible usage benchmarks. Physician review covered 50 images and approved the nine descriptor families and calculations presented. Measurements remain restricted to the information available in the supplied images and masks. Patient identifiers and physical pixel spacing are unavailable, and no independent external-cohort evaluation was performed. The dataset supports transparent reuse and methodological investigation within these stated constraints.

## Background & Summary

Public brain tumor image collections enable methodological work but often provide few reusable quantitative measurements beyond class labels and segmentation masks. BRISC contains contrast-enhanced T1-weighted images with image-level categories and expert-reviewed masks [1]. The present work extends those existing records with computational descriptors, source-pair auditing and documented validation. It does not introduce a newly recruited clinical cohort, new diagnostic labels or new manually drawn tumor masks.

The extension focuses on nine measurable descriptor families: image-space location, two-dimensional pixel size, shape, boundary characteristics, intensity and texture, internal-architecture proxies, relative T1 intensity, post-contrast appearance and within-slice component or peak counts. These families describe the supplied data; they must not be equated with findings requiring additional MRI sequences, an anatomical atlas, paired pre-contrast imaging or three-dimensional acquisition information.

## Methods

### Input data and provenance

The source was the BRISC segmentation release, identified by the local per-file manifest and the matching Figshare release record [1,2]. It contained 4,793 image-mask pairs. Images were supplied as JPEG and masks as PNG. Source diagnostic classes and image planes were inherited from the source records and file names. Original files were copied or read without editing their content. All 15,586 files in the wider source release were checked against the official manifest.

### Image and mask representation

For computation, images were decoded with Pillow and converted to grayscale without resizing, alignment or rotation. Mask pixels greater than 127 were treated as foreground. This threshold is an explicit implementation convention of this extension; it is not attributed to the original BRISC annotation protocol. Raw masks were preserved. Exact-image duplicate grouping used array shape and decoded grayscale pixel values, followed by direct array-equality checks. A subsequent native-pixel check of the duplicate groups, without grayscale conversion or thresholding, also found identical images across all 124 groups and differing original masks in 109 groups.

### Duplicate handling and cohort construction

The audit identified 109 duplicate-image groups with differing binary masks, comprising 228 records. All records in those groups were excluded from the retained measurement cohort; the procedure did not select a clinically correct mask automatically. Fifteen additional groups contained identical image and binary-mask content, comprising 30 records. One record per such group was retained, prioritizing the training split and then the file name. The resulting cohort comprised 4,550 image-unique records: 3,797 training and 753 test. Exact image uniqueness does not establish patient independence.

### Descriptor calculation

Two registered algorithms were implemented within each of the nine families, producing 72 outputs in total. Definitions, formulas, parameters, units and limitations accompany each output. The underlying calculations include mask-coordinate summaries, pixel area and moment geometry, boundary and Fourier summaries, histogram and co-occurrence statistics, deterministic intensity or texture grouping, relative intensity references, rim/core appearance measures and connected-component or distance-peak counts. These are computational descriptors, not independently established clinical labels.

The full sharing table contains 72 predictor columns; the image-sector value is encoded as a four-category integer with an explicit mapping. A second sharing table contains 18 declared representative outputs, one per algorithm. This summary is not a new set of 18 clinical features and was not selected using test performance. Each sharing table additionally contains image ID, split, inherited tumor class and plane as metadata. Those metadata columns are excluded from predictors.

### Physician review

Two physicians, دکتر رضا مسیبت and دکتر مهری فراهانی, with the reported subspecialty of endocrinology and oncology, reviewed a set of 50 images and approved all nine descriptor families and the calculations presented. The reported review date was 10 October 2026. The available record is aggregate; it does not support a numerical inter-reader agreement estimate, an independent-reading design or diagnostic accuracy. The exact English spelling of reviewer names should be confirmed before submission if named in the English manuscript.

### Numerical verification

The implementations were compared with known synthetic examples and a separate reference implementation on selected real image-mask pairs. A total of 3,551 checks were completed without a final failure. These checks concern implementation behavior and do not measure medical diagnostic accuracy. Undefined reference-intensity quantities remain missing with stated limitations, rather than being replaced by arbitrary extreme values.

### Perturbation assessment

Stability was assessed on 360 unique images, sampled across tumor class and imaging plane. Seven scenarios examined mask erosion, mask dilation, Gaussian noise with standard deviations 2 and 5, intensity gains 0.9 and 1.1, and an offset of +10. Noise conditions had three repeats. Clipped image transformations were restricted to the 0–255 range. Changes were summarized by measurement and scenario, with image-level bootstrap intervals. These analyses describe sensitivity, not clinically validated acceptability thresholds.

### Limited usage benchmarks

Engineered descriptors, classical image appearance and their fusion were assessed with histogram gradient boosting and random forest classifiers. All modes used the same fixed training/test images and five training-only folds. Fitted imputation, categorical encoding and image PCA were contained within training cross-validation. Image appearance used whole-image and supplied-mask ROI HOG/intensity representations with 64 training-fitted PCA components. Model settings were selected using training-CV macro-F1 and locked before each current test inference.

The test had already been inspected in earlier project experiments; these are exploratory demonstrations on a reused image-level test. Paired bootstrap intervals use 2,000 image resamples stratified by true class, condition on fixed fitted models and exclude patient clustering and model-training uncertainty. Multiple-comparison correction was not applied. No LLM inference was used for image interpretation, descriptor calculation or tumor classification; no external cohort was evaluated.

### Ethics and secondary use

[Insert the authors' applicable institutional determination concerning secondary use of public deidentified source data and physician-review procedures. Do not invent approval numbers or presume an exemption.]

## Data Records

The final sharing tables contain 4,550 rows. `data/features_18.csv` provides 18 representative measurements and `data/features_72.csv` provides all 72 measurements. Four metadata fields accompany each table. Definitions and limitations are included in `pipeline/columns.json` and `metadata/output_definitions.csv`; the latter retains original unencoded output names for provenance. The mapping from `F02_A_sector` to `F02_A_sector_code` is explicit in the sharing schema.

Pair-level source paths, hashes and retention decisions are recorded in `metadata/source_pair_manifest.csv`. Validation summaries, perturbation records, frozen folds and benchmark predictions are supplied in their respective directories. The original unencoded benchmark input and computational scripts are preserved in the reproducibility snapshot. Source images and masks are obtained from the original licensed repository rather than being duplicated in this GitHub working repository.

## Data Overview

| Record type | Count |
|---|---:|
| Source segmentation pairs | 4,793 |
| Retained image-unique pairs | 4,550 |
| Retained training pairs | 3,797 |
| Retained test pairs | 753 |
| Descriptor families | 9 |
| Registered algorithms | 18 |
| Full measurement outputs | 72 |

Suggested Figure 1: source-to-curated cohort flow. Suggested Figure 2: representative images, supplied masks and measurements. Keep further descriptive statistics limited and aligned with the selected journal's current scope.

## Technical Validation

Numerical checks, file provenance, exact duplicate handling and perturbation measurements support reproducible computation. Physician review supports the reported clinical review of the presented descriptor outputs but does not replace independent numerical verification. Some descriptors are sensitive to the supplied boundary: rim/core contrast, for example, had substantial median relative changes under one-pixel erosion and dilation. Such measurements require appropriate interpretation rather than a blanket robustness claim.

The limited usage benchmark produced the following test accuracies on the same 753 images. These values illustrate potential reuse and are not clinical performance guarantees.

| Classifier | Descriptors | Image appearance | Fusion |
|---|---:|---:|---:|
| Histogram gradient boosting | 95.35% | 94.95% | 97.21% |
| Random forest | 91.50% | 90.70% | 94.16% |

The reported fusion macro-F1 differences were positive within both classifier families under paired image-level intervals. Descriptor-only versus appearance-only differences were inconclusive. Full metrics and limitations are retained in the benchmark files. A limited classical HOG/PCA appearance baseline cannot support claims of superiority over state-of-the-art image encoders.

## Usage Notes

Retain the supplied training/test split for the documented benchmarks, and fit preprocessing on training data only. Never use image IDs, source paths, split labels or inherited plane metadata as descriptor predictors. Treat missing entries as undefined measurements and fit any imputation on training data. The image-sector integer is categorical. Pixel geometry cannot be interpreted as millimetres or volume without additional acquisition information. Component and texture proxies are not histopathological findings. Patient-independent or cross-institutional generalization has not been established.

## Data Availability

Source BRISC data are available at https://doi.org/10.6084/m9.figshare.30533120.v1 under the provider's stated CC BY 4.0 license. The derived dataset is maintained in the private project repository during preparation. [Insert an appropriate anonymous reviewer-access link and final formal repository DOI when actually available. The private working repository is not itself a completed archival deposit.]

## Code Availability

The duplicate-handling and feature-extraction pipeline, definitions, dependency pins and reproducibility snapshot are maintained at https://github.com/alimohamad2005/brisc-feature-dataset during preparation. The repository is private. An immutable release identifier and any required archival record should be added before submission.

## References

1. Fateh, A. et al. BRISC: Annotated Dataset for Brain Tumor Segmentation and Classification. Scientific Data 13, 361 (2026). https://doi.org/10.1038/s41597-026-06753-y
2. BRISC Dataset. BRISC: Annotated Dataset for Brain Tumor Segmentation and Classification, version 1. Figshare (2025). https://doi.org/10.6084/m9.figshare.30533120.v1
3. Scientific Data. Submission guidelines. https://www.nature.com/sdata/submission-guidelines (accessed 22 October 2026).

[Add primary method references where individual algorithms genuinely implement published definitions. Custom project combinations must be identified as such; do not manufacture citations or claim IBSI compliance.]

## Author Contributions

[Record actual named contributions. Do not automatically assign authorship to reviewers or source-dataset authors.]

## Competing Interests

[Authors to provide their actual declaration.]

## Funding

[Authors to provide actual funding information or confirm absence of specific funding.]

## Acknowledgements

[Confirm permission for any named acknowledgement and insert actual contributions.]
