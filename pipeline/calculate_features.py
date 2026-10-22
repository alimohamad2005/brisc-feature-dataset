from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse
import csv
import json
import re
import numpy as np
from PIL import Image
from feature_algorithms import extract

BASE = Path(__file__).resolve().parent
TUMORS = {'gl': 'glioma', 'me': 'meningioma', 'pi': 'pituitary', 'nt': 'no_tumor'}
PLANES = {'ax': 'axial', 'co': 'coronal', 'sa': 'sagittal'}
SECTORS = {'UL': 0, 'UR': 1, 'DL': 2, 'DR': 3}
META = ['sample_id', 'split', 'tumor_label', 'plane_label']


def compute(pair):
    image, mask = pair
    with Image.open(image) as im:
        pixels = np.asarray(im.convert('L'))
    with Image.open(mask) as im:
        binary = np.asarray(im.convert('L')) > 127
    values = extract(pixels, binary)
    match = re.fullmatch(r'brisc2025_(train|test)_\d+_([a-z]+)_([a-z]+)_[a-z0-9]+', image.stem, re.I)
    metadata = dict(sample_id=image.stem, split='', tumor_label='', plane_label='')
    if match:
        split, tumor, plane = match.groups()
        metadata.update(split=split.lower(), tumor_label=TUMORS.get(tumor.lower(), ''), plane_label=PLANES.get(plane.lower(), ''))
    values['F02_A_sector_code'] = SECTORS[values['F02_A_sector']]
    return {**metadata, **values}


def cell(value):
    if isinstance(value, (float, np.floating)) and not np.isfinite(value):
        return ''
    return value.item() if isinstance(value, np.generic) else value


def run(folder, output, workers=4):
    folder, output = Path(folder).resolve(), Path(output).resolve()
    if folder.is_relative_to(output) or output.is_relative_to(folder):
        raise ValueError('Input and output folders must be separate.')
    spec = json.loads((BASE / 'columns.json').read_text(encoding='utf-8'))
    full, selected = spec['columns_72'], spec['columns_18']
    images = sorted(p for p in folder.rglob('*') if p.is_file() and p.parent.name.lower() == 'images' and p.suffix.lower() in {'.jpg', '.jpeg', '.png'})
    if not images or len({p.stem for p in images}) != len(images):
        raise ValueError('No images found or sample names are not unique.')
    pairs = [(image, image.parent.parent / 'masks' / (image.stem + '.png')) for image in images]
    for _, mask in pairs:
        if not mask.is_file():
            raise FileNotFoundError(mask)
    masks = {p.resolve() for p in folder.rglob('*') if p.is_file() and p.parent.name.lower() == 'masks'}
    if masks != {mask.resolve() for _, mask in pairs}:
        raise ValueError('Unpaired mask files found.')
    output.mkdir(parents=True, exist_ok=True)
    paths = [output / 'features_18.csv', output / 'features_72.csv']
    temporary = [p.with_suffix('.csv.tmp') for p in paths]
    try:
        with temporary[0].open('w', encoding='utf-8-sig', newline='') as first, temporary[1].open('w', encoding='utf-8-sig', newline='') as second:
            small = csv.DictWriter(first, fieldnames=META + selected)
            large = csv.DictWriter(second, fieldnames=META + full)
            small.writeheader()
            large.writeheader()
            with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
                for i, row in enumerate(pool.map(compute, pairs), 1):
                    small.writerow({key: cell(row[key]) for key in META + selected})
                    large.writerow({key: cell(row[key]) for key in META + full})
                    if i % 250 == 0 or i == len(pairs):
                        print(f'Computed {i}/{len(pairs)}', flush=True)
        for source, target in zip(temporary, paths):
            source.replace(target)
    except Exception:
        for path in temporary:
            path.unlink(missing_ok=True)
        raise
    return paths


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', type=Path, default=BASE.parent / 'work' / 'duplicates' / '03_clean')
    parser.add_argument('--output', type=Path, default=BASE.parent / 'work' / 'features')
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    run(args.input, args.output, args.workers)
