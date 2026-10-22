from __future__ import annotations
import math
from typing import Any
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull
EPS = 1e-12

def otsu_threshold(values: np.ndarray, bins: int=256) -> float:
    finite = np.asarray(values, dtype=np.float64)
    finite = finite[np.isfinite(finite)]
    if finite.size == 0:
        return float('nan')
    vmin = float(finite.min())
    vmax = float(finite.max())
    if vmax <= vmin + EPS:
        return vmin
    histogram, edges = np.histogram(finite, bins=bins, range=(vmin, vmax))
    probability = histogram.astype(np.float64)
    probability /= probability.sum() + EPS
    centers = (edges[:-1] + edges[1:]) * 0.5
    omega = np.cumsum(probability)
    mu = np.cumsum(probability * centers)
    mu_total = mu[-1]
    between = (mu_total * omega - mu) ** 2 / (omega * (1.0 - omega) + EPS)
    between[(omega <= EPS) | (omega >= 1.0 - EPS)] = -np.inf
    index = int(np.argmax(between))
    return float(centers[index])

def largest_component(mask: np.ndarray) -> np.ndarray:
    labels, count = ndi.label(mask, structure=np.ones((3, 3), dtype=np.uint8))
    if count == 0:
        return np.zeros_like(mask, dtype=bool)
    areas = np.bincount(labels.ravel())
    areas[0] = 0
    return labels == int(np.argmax(areas))

def estimate_brain_mask(image: np.ndarray, tumor_mask: np.ndarray) -> np.ndarray:
    smooth = ndi.gaussian_filter(image, sigma=1.2)
    positive = smooth[smooth > 3.0]
    threshold = otsu_threshold(positive) if positive.size else 3.0
    threshold = max(4.0, float(threshold))
    brain = smooth > threshold
    brain = ndi.binary_closing(brain, structure=np.ones((5, 5), dtype=bool), iterations=2)
    brain = ndi.binary_fill_holes(brain)
    brain = largest_component(brain)
    brain |= tumor_mask
    return brain

def tumor_boundary(mask: np.ndarray) -> np.ndarray:
    eroded = ndi.binary_erosion(mask, structure=np.ones((3, 3), dtype=bool), border_value=0)
    return mask & ~eroded

def grid_perimeter(mask: np.ndarray) -> float:
    padded = np.pad(mask.astype(np.int8), 1, mode='constant')
    horizontal = np.abs(np.diff(padded, axis=1)).sum()
    vertical = np.abs(np.diff(padded, axis=0)).sum()
    return float(horizontal + vertical)

def mask_coordinates(mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    y, x = np.nonzero(mask)
    return (y.astype(np.float64), x.astype(np.float64))

def moment_geometry(mask: np.ndarray) -> dict[str, float]:
    y, x = mask_coordinates(mask)
    if x.size == 0:
        return {key: float('nan') for key in ('area', 'cx', 'cy', 'major', 'minor', 'bbox_width', 'bbox_height', 'eccentricity', 'aspect_ratio')}
    area = float(x.size)
    cx = float(x.mean())
    cy = float(y.mean())
    bbox_width = float(x.max() - x.min() + 1.0)
    bbox_height = float(y.max() - y.min() + 1.0)
    if x.size > 1:
        centered = np.vstack((x - cx, y - cy))
        covariance = centered @ centered.T / float(x.size)
        eigenvalues = np.linalg.eigvalsh(covariance)[::-1]
        eigenvalues = np.maximum(eigenvalues, 0.0)
        major = 4.0 * math.sqrt(float(eigenvalues[0]))
        minor = 4.0 * math.sqrt(float(eigenvalues[1]))
        eccentricity = math.sqrt(max(0.0, 1.0 - float(eigenvalues[1]) / (float(eigenvalues[0]) + EPS)))
    else:
        major = minor = eccentricity = 0.0
    return {'area': area, 'cx': cx, 'cy': cy, 'major': float(major), 'minor': float(minor), 'bbox_width': bbox_width, 'bbox_height': bbox_height, 'eccentricity': float(eccentricity), 'aspect_ratio': float(bbox_width / (bbox_height + EPS))}

def convex_hull_area(mask: np.ndarray) -> float:
    y, x = np.nonzero(tumor_boundary(mask))
    if x.size < 3:
        return float(mask.sum())
    points = np.column_stack((x, y))
    try:
        return max(float(ConvexHull(points).volume), float(mask.sum()))
    except Exception:
        return float(mask.sum())

def hu_moments(mask: np.ndarray) -> np.ndarray:
    y, x = mask_coordinates(mask)
    if x.size == 0:
        return np.full(7, np.nan, dtype=np.float64)
    cx = x.mean()
    cy = y.mean()
    x0 = x - cx
    y0 = y - cy
    mu00 = float(x.size)

    def eta(p: int, q: int) -> float:
        mu = float(np.sum(x0 ** p * y0 ** q))
        gamma = 1.0 + 0.5 * (p + q)
        return mu / (mu00 ** gamma + EPS)
    n20, n02, n11 = (eta(2, 0), eta(0, 2), eta(1, 1))
    n30, n12, n21, n03 = (eta(3, 0), eta(1, 2), eta(2, 1), eta(0, 3))
    values = np.array([n20 + n02, (n20 - n02) ** 2 + 4.0 * n11 ** 2, (n30 - 3.0 * n12) ** 2 + (3.0 * n21 - n03) ** 2, (n30 + n12) ** 2 + (n21 + n03) ** 2, (n30 - 3.0 * n12) * (n30 + n12) * ((n30 + n12) ** 2 - 3.0 * (n21 + n03) ** 2) + (3.0 * n21 - n03) * (n21 + n03) * (3.0 * (n30 + n12) ** 2 - (n21 + n03) ** 2), (n20 - n02) * ((n30 + n12) ** 2 - (n21 + n03) ** 2) + 4.0 * n11 * (n30 + n12) * (n21 + n03), (3.0 * n21 - n03) * (n30 + n12) * ((n30 + n12) ** 2 - 3.0 * (n21 + n03) ** 2) - (n30 - 3.0 * n12) * (n21 + n03) * (3.0 * (n30 + n12) ** 2 - (n21 + n03) ** 2)], dtype=np.float64)
    return -np.sign(values) * np.log10(np.abs(values) + 1e-30)

def radial_fourier_descriptor(mask: np.ndarray, bins: int=128, coefficients: int=10) -> np.ndarray:
    boundary = tumor_boundary(mask)
    y, x = mask_coordinates(boundary)
    if x.size < 3:
        return np.full(coefficients, np.nan, dtype=np.float64)
    all_y, all_x = mask_coordinates(mask)
    cx = float(all_x.mean())
    cy = float(all_y.mean())
    angles = (np.arctan2(y - cy, x - cx) + 2.0 * np.pi) % (2.0 * np.pi)
    radii = np.hypot(x - cx, y - cy)
    indices = np.floor(angles / (2.0 * np.pi) * bins + 1e-12).astype(int) % bins
    signature = np.full(bins, np.nan, dtype=np.float64)
    for index in np.unique(indices):
        signature[index] = float(np.max(radii[indices == index]))
    valid = np.flatnonzero(np.isfinite(signature))
    if valid.size < 2:
        return np.full(coefficients, np.nan, dtype=np.float64)
    extended_x = np.concatenate((valid - bins, valid, valid + bins))
    extended_y = np.tile(signature[valid], 3)
    signature = np.interp(np.arange(bins), extended_x, extended_y)
    spectrum = np.abs(np.fft.rfft(signature - signature.mean()))
    scale = float(np.mean(signature)) + EPS
    result = spectrum[1:coefficients + 1] / scale
    if result.size < coefficients:
        result = np.pad(result, (0, coefficients - result.size), constant_values=np.nan)
    return result.astype(np.float64)

def histogram_entropy(values: np.ndarray, bins: int=32) -> float:
    values = np.asarray(values, dtype=np.float64)
    if values.size == 0:
        return float('nan')
    histogram, _ = np.histogram(values, bins=bins, range=(0.0, 255.0))
    probability = histogram.astype(np.float64) / (histogram.sum() + EPS)
    probability = probability[probability > 0.0]
    return float(-np.sum(probability * np.log2(probability)))

def deterministic_kmeans_1d(values: np.ndarray, clusters: int=3, iterations: int=30) -> tuple[np.ndarray, np.ndarray]:
    values = np.asarray(values, dtype=np.float64).ravel()
    if values.size == 0:
        return (np.array([], dtype=np.int16), np.full(clusters, np.nan))
    if np.allclose(values, values[0]):
        labels = np.zeros(values.size, dtype=np.int16)
        centers = np.full(clusters, values[0], dtype=np.float64)
        return (labels, centers)
    centers = np.percentile(values, np.linspace(10.0, 90.0, clusters)).astype(np.float64)
    labels = np.zeros(values.size, dtype=np.int16)
    for _ in range(iterations):
        distances = np.abs(values[:, None] - centers[None, :])
        new_labels = np.argmin(distances, axis=1).astype(np.int16)
        new_centers = centers.copy()
        for index in range(clusters):
            selected = values[new_labels == index]
            if selected.size:
                new_centers[index] = selected.mean()
        if np.array_equal(new_labels, labels) and np.allclose(new_centers, centers):
            labels = new_labels
            centers = new_centers
            break
        labels = new_labels
        centers = new_centers
    order = np.argsort(centers)
    inverse = np.empty_like(order)
    inverse[order] = np.arange(order.size)
    return (inverse[labels].astype(np.int16), centers[order])

def masked_glcm_features(image: np.ndarray, mask: np.ndarray, levels: int=16) -> dict[str, float]:
    if int(mask.sum()) < 20:
        return {key: float('nan') for key in ('contrast', 'homogeneity', 'energy', 'correlation')}
    quantized = np.floor(np.clip(image, 0.0, 255.0) / 256.0 * levels).astype(np.int16)
    quantized = np.clip(quantized, 0, levels - 1)
    matrix = np.zeros((levels, levels), dtype=np.float64)
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        y0a = max(0, -dy)
        y1a = image.shape[0] - max(0, dy)
        x0a = max(0, -dx)
        x1a = image.shape[1] - max(0, dx)
        y0b = max(0, dy)
        y1b = image.shape[0] - max(0, -dy)
        x0b = max(0, dx)
        x1b = image.shape[1] - max(0, -dx)
        valid = mask[y0a:y1a, x0a:x1a] & mask[y0b:y1b, x0b:x1b]
        if not np.any(valid):
            continue
        first = quantized[y0a:y1a, x0a:x1a][valid]
        second = quantized[y0b:y1b, x0b:x1b][valid]
        counts = np.bincount(first * levels + second, minlength=levels * levels).reshape(levels, levels)
        matrix += counts + counts.T
    total = matrix.sum()
    if total <= 0.0:
        return {key: float('nan') for key in ('contrast', 'homogeneity', 'energy', 'correlation')}
    probability = matrix / total
    i, j = np.indices(probability.shape)
    contrast = float(np.sum(probability * (i - j) ** 2))
    homogeneity = float(np.sum(probability / (1.0 + (i - j) ** 2)))
    energy = float(np.sum(probability ** 2))
    pi = probability.sum(axis=1)
    pj = probability.sum(axis=0)
    mui = float(np.sum(np.arange(levels) * pi))
    muj = float(np.sum(np.arange(levels) * pj))
    sdi = math.sqrt(float(np.sum((np.arange(levels) - mui) ** 2 * pi)))
    sdj = math.sqrt(float(np.sum((np.arange(levels) - muj) ** 2 * pj)))
    correlation = float(np.sum(probability * (i - mui) * (j - muj)) / (sdi * sdj + EPS))
    return {'contrast': contrast, 'homogeneity': homogeneity, 'energy': energy, 'correlation': correlation}

def significant_component_count(mask: np.ndarray, minimum_area: float) -> int:
    labels, count = ndi.label(mask, structure=np.ones((3, 3), dtype=np.uint8))
    if count == 0:
        return 0
    areas = np.bincount(labels.ravel())[1:]
    return int(np.sum(areas >= minimum_area))

def distance_peak_instance_count(mask: np.ndarray) -> int:
    labels, component_count = ndi.label(mask, structure=np.ones((3, 3), dtype=np.uint8))
    total_instances = 0
    for component_id in range(1, component_count + 1):
        component = labels == component_id
        area = int(component.sum())
        if area < 3:
            continue
        distance = ndi.distance_transform_edt(component)
        maximum = float(distance.max())
        radius_scale = max(2, int(round(math.sqrt(area / math.pi) * 0.35)))
        local = ndi.maximum_filter(distance, size=2 * radius_scale + 1, mode='constant')
        peaks = component & (distance >= local - EPS) & (distance >= 0.35 * maximum)
        peak_labels, peak_count = ndi.label(peaks, structure=np.ones((3, 3), dtype=np.uint8))
        if peak_count > 1:
            peak_areas = np.bincount(peak_labels.ravel())[1:]
            peak_count = int(np.sum(peak_areas >= 1))
        total_instances += max(1, int(peak_count))
    return int(total_instances)

def extract_features(image: np.ndarray, mask: np.ndarray) -> dict[str, Any]:
    if image.shape != mask.shape:
        raise ValueError(f'Image/mask shape mismatch: {image.shape} vs {mask.shape}')
    if not np.any(mask):
        raise ValueError('Tumor mask is empty after thresholding')
    height, width = image.shape
    brain = estimate_brain_mask(image, mask)
    boundary = tumor_boundary(mask)
    geometry = moment_geometry(mask)
    tumor_values = image[mask]
    reference_values = image[brain & ~mask]
    output: dict[str, Any] = {}
    cx = geometry['cx']
    cy = geometry['cy']
    output['F02_A_centroid_x_norm'] = cx / width
    output['F02_A_centroid_y_norm'] = cy / height
    output['F02_A_sector'] = ('U' if cy < height / 2.0 else 'D') + ('L' if cx < width / 2.0 else 'R')
    tumor_y, tumor_x = mask_coordinates(mask)
    median_x = float(np.median(tumor_x))
    median_y = float(np.median(tumor_y))
    brain_geometry = moment_geometry(brain)
    brain_radius = math.sqrt(float(brain.sum()) / math.pi)
    output['F02_B_median_x_norm'] = median_x / width
    output['F02_B_median_y_norm'] = median_y / height
    output['F02_B_midline_distance_norm'] = abs(median_x - width / 2.0) / (width / 2.0 + EPS)
    output['F02_B_radial_distance_norm'] = math.hypot(median_x - brain_geometry['cx'], median_y - brain_geometry['cy']) / (brain_radius + EPS)
    area = int(mask.sum())
    output['F03_A_area_px2'] = area
    output['F03_A_brain_area_fraction'] = area / (float(brain.sum()) + EPS)
    output['F03_B_equivalent_diameter_px'] = math.sqrt(4.0 * area / math.pi)
    output['F03_B_major_axis_px'] = geometry['major']
    output['F03_B_minor_axis_px'] = geometry['minor']
    output['F03_B_bbox_width_px'] = geometry['bbox_width']
    output['F03_B_bbox_height_px'] = geometry['bbox_height']
    perimeter = grid_perimeter(mask)
    hull_area = convex_hull_area(mask)
    output['F04_A_circularity'] = 4.0 * math.pi * area / (perimeter ** 2 + EPS)
    output['F04_A_eccentricity'] = geometry['eccentricity']
    output['F04_A_solidity'] = area / (hull_area + EPS)
    output['F04_A_aspect_ratio'] = geometry['aspect_ratio']
    for index, value in enumerate(hu_moments(mask), start=1):
        output[f'F04_B_hu{index}'] = float(value)
    for index, value in enumerate(radial_fourier_descriptor(mask), start=1):
        output[f'F04_B_fd{index}'] = float(value)
    gradient_x = ndi.sobel(image, axis=1, mode='reflect') / 8.0
    gradient_y = ndi.sobel(image, axis=0, mode='reflect') / 8.0
    gradient = np.hypot(gradient_x, gradient_y)
    boundary_gradient = gradient[boundary]
    boundary_mean = float(np.mean(boundary_gradient))
    output['F05_A_boundary_gradient_mean'] = boundary_mean
    output['F05_A_boundary_gradient_cv'] = float(np.std(boundary_gradient) / (boundary_mean + EPS))
    output['F05_A_roughness'] = perimeter / (2.0 * math.sqrt(math.pi * area) + EPS)
    scale_cv: list[float] = []
    scale_mean: list[float] = []
    for sigma in (1.0, 2.0, 4.0):
        smooth = ndi.gaussian_filter(image, sigma=sigma)
        gx = ndi.sobel(smooth, axis=1, mode='reflect') / 8.0
        gy = ndi.sobel(smooth, axis=0, mode='reflect') / 8.0
        values = np.hypot(gx, gy)[boundary]
        mean_value = float(np.mean(values))
        scale_mean.append(mean_value)
        scale_cv.append(float(np.std(values) / (mean_value + EPS)))
    output['F05_B_multiscale_gradient_heterogeneity'] = float(np.mean(scale_cv))
    output['F05_B_multiscale_gradient_mean'] = float(np.mean(scale_mean))
    percentiles = np.percentile(tumor_values, (10, 25, 50, 75, 90))
    for label, value in zip(('p10', 'p25', 'median', 'p75', 'p90'), percentiles):
        output[f'F06_A_{label}'] = float(value)
    output['F06_A_entropy'] = histogram_entropy(tumor_values)
    glcm = masked_glcm_features(image, mask)
    for key, value in glcm.items():
        output[f'F06_B_glcm_{key}'] = value
    intensity_labels, _ = deterministic_kmeans_1d(tumor_values, clusters=3)
    fractions = np.bincount(intensity_labels, minlength=3).astype(np.float64)
    fractions /= fractions.sum() + EPS
    for index, value in enumerate(fractions, start=1):
        output[f'F06_B_cluster{index}_fraction'] = float(value)
    threshold = otsu_threshold(tumor_values)
    dark = mask & (image <= threshold)
    minimum_subregion = max(5.0, 0.01 * area)
    output['F07_A_dark_subregion_fraction'] = float(dark.sum() / (area + EPS))
    output['F07_A_dark_subregion_count'] = significant_component_count(dark, minimum_subregion)
    output['F07_A_otsu_threshold'] = float(threshold)
    mean5 = ndi.uniform_filter(image, size=5, mode='reflect')
    mean_sq5 = ndi.uniform_filter(image * image, size=5, mode='reflect')
    local_variance = np.maximum(mean_sq5 - mean5 * mean5, 0.0)
    texture_values = local_variance[mask]
    texture_labels, _ = deterministic_kmeans_1d(texture_values, clusters=3)
    texture_fractions = np.bincount(texture_labels, minlength=3).astype(np.float64)
    texture_fractions /= texture_fractions.sum() + EPS
    nonzero_fraction = texture_fractions[texture_fractions > 0.0]
    output['F07_B_texture_cluster_entropy'] = float(-np.sum(nonzero_fraction * np.log2(nonzero_fraction)))
    output['F07_B_dominant_texture_fraction'] = float(texture_fractions.max())
    high_texture = np.zeros_like(mask, dtype=bool)
    high_texture[mask] = texture_labels == 2
    output['F07_B_high_texture_component_count'] = significant_component_count(high_texture, minimum_subregion)
    output['F07_B_local_variance_cv'] = float(np.std(texture_values) / (np.mean(texture_values) + EPS))
    reference_mean = float(np.mean(reference_values)) if reference_values.size else float('nan')
    output['F08_A_tumor_brain_mean_ratio'] = float(np.mean(tumor_values) / (reference_mean + EPS)) if reference_mean > EPS else float('nan')
    reference_median = float(np.median(reference_values)) if reference_values.size else float('nan')
    reference_mad = float(np.median(np.abs(reference_values - reference_median))) if reference_values.size else float('nan')
    output['F08_B_robust_t1_z'] = float((np.median(tumor_values) - reference_median) / (1.4826 * reference_mad + EPS)) if reference_mad > EPS else float('nan')
    minimum_component_area = max(3.0, 0.005 * area)
    output['F19_A_component_count'] = significant_component_count(mask, minimum_component_area)
    output['F19_B_distance_peak_instance_count'] = distance_peak_instance_count(mask)
    return output

def f12_features(image, mask):
    if image.shape != mask.shape or not mask.any():
        raise ValueError('Invalid image/mask pair')
    image = np.asarray(image, dtype=np.float64)
    dist = ndi.distance_transform_edt(mask)
    dmax = float(dist.max())
    rim = mask & (dist <= max(1.0, 0.25 * dmax))
    core = mask & (dist >= 0.6 * dmax)
    v = image[mask]
    scale = float(np.percentile(v, 90) - np.percentile(v, 10))
    delta = float(np.median(image[rim]) - np.median(image[core]))
    contrast = delta / scale if scale > 1e-08 else 0.0
    bright = mask & (image > otsu_threshold(v)) if np.ptp(v) > 1e-08 else mask.copy()
    cavities = ndi.binary_fill_holes(bright) & ~bright & mask
    return dict(F12_A_rim_core_contrast=contrast, F12_A_rim_median=float(np.median(image[rim])), F12_A_core_median=float(np.median(image[core])), F12_A_dynamic_range=scale, F12_B_bright_fraction=float(bright.sum() / mask.sum()), F12_B_rim_bright_coverage=float((bright & rim).sum() / rim.sum()), F12_B_enclosed_dark_fraction=float(cavities.sum() / mask.sum()), F12_B_bright_component_count=significant_component_count(bright, max(5, 0.01 * mask.sum())), F12_status='DESCRIPTOR_ONLY', F12_warning='Uniform intensity' if scale <= 1e-08 else 'Expert pattern label required')

def extract(image, mask):
    image = np.asarray(image, dtype=np.float64)
    mask = np.asarray(mask, dtype=bool)
    if image.ndim != 2 or image.shape != mask.shape or (not mask.any()):
        raise ValueError('Invalid 2D image/mask pair')
    if not np.isfinite(image).all():
        raise ValueError('Nonfinite image intensity')
    out = extract_features(image, mask)
    out.update(f12_features(image, mask))
    brain = estimate_brain_mask(image, mask)
    reference = image[brain & ~mask]
    flags = []
    if len(reference) == 0 or float(np.mean(reference)) <= 1e-12:
        out['F08_A_tumor_brain_mean_ratio'] = np.nan
        flags.append('reference_mean_unavailable')
    if len(reference) == 0 or float(np.median(np.abs(reference - np.median(reference)))) <= 1e-12:
        out['F08_B_robust_t1_z'] = np.nan
        flags.append('reference_MAD_zero_or_unavailable')
    if out['F12_A_dynamic_range'] <= 1e-08:
        flags.append('uniform_ROI_F12_contrast_zero_convention')
    if mask.sum() < 20:
        flags.append('GLCM_ROI_below_20_pixels')
    if mask[0].any() or mask[-1].any() or mask[:, 0].any() or mask[:, -1].any():
        flags.append('mask_touches_image_border')
    out['reference_area_px2'] = int((brain & ~mask).sum())
    out['estimated_foreground_area_px2'] = int(brain.sum())
    out['reference_MAD'] = float(np.median(np.abs(reference - np.median(reference)))) if len(reference) else np.nan
    out['quality_flags'] = ';'.join(flags)
    return out
