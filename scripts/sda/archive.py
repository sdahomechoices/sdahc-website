"""Prepare verified NDIA files locally for assisted upload. No remote access."""
import hashlib
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path('data/sda')


def records():
    manifest = json.loads((ROOT / 'manifest.json').read_text())
    entries = [(day, meta) for day, meta in manifest.items()]
    for path in sorted((ROOT/'raw').glob('*.json')):
        meta = json.loads(path.read_text())
        entries.append((meta.pop('date'), meta))
    for day, meta in entries:
        digest = meta['sha256']
        if not re.fullmatch('[a-f0-9]{64}', digest):
            raise ValueError('Invalid digest')
        q, year = meta['quarter'].split()
        if not re.fullmatch(r'Q[1-4]', q) or not re.fullmatch(r'20\d\d-\d\d', year):
            raise ValueError('Invalid quarter')
        folder = q + date.fromisoformat(day).strftime(' - %B %Y')
        data = (ROOT / 'raw' / (digest + '.xlsx')).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError('Archive digest mismatch')
        name = f'NDIA Supplement P {day} {digest[:16]}'
        notes = (json.dumps({'date': day, **meta}, sort_keys=True, indent=2)+'\n').encode()
        yield year, folder, name+'.xlsx', data
        yield year, folder, name+'.json', notes


def packages():
    from io import BytesIO
    from zipfile import ZipFile, ZipInfo
    rows = iter(records())
    for year, folder, filename, body in rows:
        _, _, note_name, notes = next(rows)
        stream = BytesIO()
        with ZipFile(stream, 'w') as bundle:
            bundle.writestr(ZipInfo(filename), body)
            bundle.writestr(ZipInfo(note_name), notes)
        yield year, folder, [
            (filename.replace('.xlsx', ' original.zip'), stream.getvalue()),
            (note_name, notes), (filename, body)]


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    if args.destination.resolve().is_relative_to(Path.cwd().resolve()):
        parser.error('Choose a folder outside the public repository')
    for year, folder, files in packages():
        target = args.destination/year/folder
        target.mkdir(parents=True,exist_ok=True)
        for name, data in files:
            path = target/name
            if path.exists() and path.read_bytes() == data:
                continue
            with path.open('xb') as out:
                out.write(data)
