from pathlib import Path
from urllib.request import urlopen, Request
import hashlib
import json
import shutil
import zipfile

BASE = Path(__file__).resolve().parent
DESTINATION = BASE / 'data/source'

def main():
    record = json.loads((BASE / 'provenance/brisc_figshare_record.json').read_text(encoding='utf-8'))
    item = next(f for f in record['files'] if f['name'] == 'brisc2025.zip')
    archive = BASE / 'work/brisc2025.zip'
    archive.parent.mkdir(exist_ok=True)
    if not archive.exists():
        request = Request(item['download_url'], headers={'User-Agent':'BRISC-feature-dataset'})
        with urlopen(request, timeout=60) as response, archive.open('wb') as output:
            shutil.copyfileobj(response, output)
    digest = hashlib.md5(archive.read_bytes()).hexdigest()
    if digest != item['computed_md5']:
        raise ValueError('Source archive does not match recorded repository checksum.')
    DESTINATION.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as bundle:
        for member in bundle.infolist():
            parts = Path(member.filename.replace('\\','/')).parts
            if 'segmentation_task' not in parts:
                continue
            relative = Path(*parts[parts.index('segmentation_task'):])
            target = (DESTINATION / relative).resolve()
            if not target.is_relative_to(DESTINATION.resolve()):
                raise ValueError('Unsafe archive path.')
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                content = bundle.read(member)
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.exists() and target.read_bytes() != content:
                    raise ValueError('Existing source file differs: ' + str(target))
                if not target.exists():
                    target.write_bytes(content)
    print('Source image-mask pairs ready:', DESTINATION / 'segmentation_task')

if __name__ == '__main__':
    main()
