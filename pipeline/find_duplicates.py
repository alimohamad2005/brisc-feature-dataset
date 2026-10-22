from pathlib import Path
from collections import defaultdict
import argparse
import hashlib
import shutil
import numpy as np
from PIL import Image

BASE = Path(__file__).resolve().parent


def digest(array):
    return hashlib.sha256(str(array.shape).encode() + np.ascontiguousarray(array).tobytes()).hexdigest()


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_pairs(folder):
    images = sorted(p for p in folder.rglob('*') if p.is_file() and p.parent.name.lower() == 'images' and p.suffix.lower() in {'.jpg', '.jpeg', '.png'})
    if not images:
        raise ValueError('No images found. Use train/images and train/masks, or images and masks.')
    pairs = []
    for image in images:
        mask = image.parent.parent / 'masks' / (image.stem + '.png')
        if not mask.is_file():
            raise FileNotFoundError(mask)
        pairs.append((image, mask))
    used = {mask.resolve() for _, mask in pairs}
    masks = {p.resolve() for p in folder.rglob('*') if p.is_file() and p.parent.name.lower() == 'masks'}
    if used != masks or len(used) != len(pairs):
        raise ValueError('Images and masks must have a unique one-to-one match.')
    return pairs


def run(folder, output):
    folder, output = Path(folder).resolve(), Path(output).resolve()
    if output.is_relative_to(folder) or folder.is_relative_to(output):
        raise ValueError('Input and output folders must be separate.')
    groups = defaultdict(list)
    for i, (image, mask) in enumerate(read_pairs(folder), 1):
        with Image.open(image) as im:
            pixels = np.asarray(im.convert('L'))
        with Image.open(mask) as im:
            binary = np.asarray(im.convert('L')) > 127
        if pixels.shape != binary.shape or not binary.any():
            raise ValueError('Empty or misaligned mask: ' + str(mask))
        groups[digest(pixels)].append((image, mask, digest(binary)))
        if i % 500 == 0:
            print(f'Scanned {i} image-mask pairs', flush=True)
    categories = ['01_same_mask', '02_different_masks', '03_clean']
    plan = {}
    counts = dict(source_pairs=0, same_mask_groups=0, different_mask_groups=0, clean_pairs=0)

    def priority(record):
        relative = record[0].relative_to(folder)
        return (0 if 'train' in relative.parts else 1 if 'test' in relative.parts else 2, relative.as_posix())

    def add(record, destination):
        for source in record[:2]:
            target = destination / source.relative_to(folder)
            if target in plan:
                raise ValueError('Output path collision: ' + str(target))
            plan[target] = source

    ordered = sorted(groups.values(), key=lambda records: min(r[0].relative_to(folder).as_posix() for r in records))
    for records in ordered:
        records.sort(key=priority)
        counts['source_pairs'] += len(records)
        if len(records) == 1:
            add(records[0], output / '03_clean')
            counts['clean_pairs'] += 1
            continue
        reference = None
        variants = {}
        for image, mask, key in records:
            with Image.open(image) as im:
                pixels = np.asarray(im.convert('L'))
            with Image.open(mask) as im:
                binary = np.asarray(im.convert('L')) > 127
            if reference is None:
                reference = pixels
            elif not np.array_equal(reference, pixels):
                raise ValueError('Image hash collision.')
            if key in variants and not np.array_equal(variants[key], binary):
                raise ValueError('Mask hash collision.')
            variants[key] = binary
        same = len(variants) == 1
        counter = 'same_mask_groups' if same else 'different_mask_groups'
        counts[counter] += 1
        destination = output / ('01_same_mask' if same else '02_different_masks') / f'Group_{counts[counter]:03d}'
        for record in records:
            add(record, destination)
        if same:
            add(records[0], output / '03_clean')
            counts['clean_pairs'] += 1
    existing = {p for p in output.rglob('*') if p.is_file()} if output.exists() else set()
    if existing - set(plan):
        raise ValueError('Output contains files from another run. Choose a new --output folder.')
    for target, source in plan.items():
        if target.exists() and file_hash(target) != file_hash(source):
            raise ValueError('Existing output differs; choose a new --output folder: ' + str(target))
    for category in categories:
        (output / category).mkdir(parents=True, exist_ok=True)
    for target, source in plan.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copy2(source, target)
        if file_hash(source) != file_hash(target):
            raise IOError('Copy verification failed: ' + str(target))
    for name, count in counts.items():
        print(f'{name}: {count}', flush=True)
    return counts


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', type=Path, default=BASE.parent / 'data' / 'source' / 'segmentation_task')
    parser.add_argument('--output', type=Path, default=BASE.parent / 'work' / 'duplicates')
    args = parser.parse_args()
    run(args.input, args.output)
