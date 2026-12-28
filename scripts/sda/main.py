"""Run from repo root. Online acquisition and deterministic offline replay."""
import calendar
import hashlib
import json
import re
import subprocess
import sys
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

import pandas as pd
from source import workbook

ROOT = Path('data/sda')
RAW = ROOT / 'raw'
MANIFEST = ROOT / 'manifest.json'
SCHEMA = json.loads(Path(__file__).with_name('schema.json').read_text())
STATES = 'ACT NSW NT QLD SA TAS VIC WA'.split()
HOST = 'https://dataresearch.ndis.gov.au'
INDEX = HOST + '/reports-and-analyses/quarterly-report-supplements'
START = '2026-03-31'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')


def fetch(url):
    require(re.fullmatch(re.escape(HOST) + r'/media/\d+/download\?attachment', url)
            or url == INDEX, 'Unexpected source URL')
    return subprocess.check_output(['curl', '-fsS', '--retry', '3', '--max-time', '90',
                                    '--max-filesize', '25000000', url])


class Index(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = {}
        self.href = None

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.href = dict(attrs).get('href')
            self.label = ''

    def handle_data(self, data):
        if self.href:
            self.label += data

    def handle_endtag(self, tag):
        if tag != 'a' or not self.href:
            return
        href, self.href = self.href, None
        label = ' '.join(self.label.split())
        if not re.match(r'Supplement P\b', label, re.I):
            return
        match = re.search(r'(20\d\d)-(\d\d) Q([1-4])', label)
        if not match:
            require(not re.search(r'20(?:2[5-9]|[3-9]\d)',label), label)
            return
        y, end, q = map(int, match.groups())
        m = (9, 12, 3, 6)[q-1]
        year = y + (q > 2)
        key = date(year, m, calendar.monthrange(year, m)[1]).isoformat()
        if key >= START:
            require(end == (y+1) % 100 and key not in self.links, label)
            self.links[key] = dict(url=HOST + href, quarter=f'Q{q} {y}-{end:02}')


def acquire(records):
    index = Index()
    index.feed(fetch(INDEX).decode())
    require(START in index.links and records.keys() <= index.links.keys(), 'Incomplete NDIA index')
    RAW.mkdir(parents=True, exist_ok=True)
    revisions = []
    for key, meta in sorted(index.links.items()):
        body = fetch(meta['url'])
        digest = hashlib.sha256(body).hexdigest()
        path = RAW / (digest + '.xlsx')
        if not path.exists():
            path.write_bytes(body)
        entry = dict(**meta, sha256=digest, downloaded=datetime.now(timezone.utc).isoformat())
        if key in records and records[key]['sha256'] != digest:
            write(RAW / (digest + '.json'), dict(entry, date=key))
            revisions.append(key)
        elif key not in records:
            records[key] = entry
            write(MANIFEST, dict(sorted(records.items())))
    require(not revisions, f'NDIA revision requires review: {revisions}')


def number(v):
    if v in (None, 'n/a', '-') or re.fullmatch(r'<[\d,]+', str(v)):
        return None
    require(isinstance(v, int) or re.fullmatch(r'\$?\d{1,3}(,\d{3})*', str(v)), repr(v))
    n = int(str(v).replace('$', '').replace(',', ''))
    require(n >= 0, repr(v))
    return n


def extract(key, meta):
    path = RAW / (meta['sha256'] + '.xlsx')
    require(hashlib.sha256(path.read_bytes()).hexdigest() == meta['sha256'], str(path))
    book = workbook(path)
    require([n for n in book.sheetnames if n.startswith('Table P.')] ==
            [f'Table P.{i}' for i in range(1,19)], 'Supplement P sheet list changed')
    label = date.fromisoformat(key).strftime('%d %B %Y')
    tables, alerts, suppressed = {}, [], {}
    for i, spec in SCHEMA.items():
        name = 'Table P.' + i
        rows = iter(book[name].values)
        title = next(rows)[0].replace('Specialist Disability Accommodation (SDA)', 'SDA').replace(
            'Supported Independent Living (SIL)', 'SIL')
        headers = list(next(rows))
        while headers and headers[-1] is None:
            headers.pop()
        headers = [str(v).strip() for v in headers]
        if i == '3':
            q = meta['quarter']
            if key == '2026-09-30' and title == spec['title'] + ' in quarter 4, 2025-26' and headers == ['State/Territory', 'Providers']:
                alerts.append(f'P.3 date/header mismatch: {title}, {headers}')
                continue
            if headers != ['State/Territory', f'Providers of SDA supports active in quarter {q[1]}, {q[3:]}'] or not title.endswith(label):
                raise ValueError(f'P.3 date/header mismatch: {title}, {headers}')
        else:
            require(headers == spec['columns'], f'{name} header {headers}')
        require(title.strip() == spec['title'] + ' as at ' + label, title)
        table = tables[i] = {}
        for row, cells in enumerate(rows, 3):
            geo = cells[0]
            if i == '1' and geo == 'ACT' and row == 89 and 'ACT' in table:
                geo = 'ACT - district'
            require(geo and geo not in table, f'{name} duplicate/empty {geo}')
            values = cells[1:{'1': 3, '2': 2}.get(i, len(headers))]
            nums = [number(v) for v in values]
            if None in nums:
                suppressed[f'{name}:{row}'] = list(values)
            table[geo] = [row, *nums]
            if geo in ('National', 'Total'):
                table['AU'] = table.pop(geo)
                break
        require(set(STATES + ['AU']) <= table.keys(), name)
    book.close()
    return dict(date=key, label=label, **meta, tables=tables, alerts=alerts,
                unavailable=suppressed, paid=None, paidStatus='not_reported')


def validate(x, prev):
    t = x['tables']
    for i in ('4','5','6','8','9','10'):
        table = t[i]
        for geo, row in table.items():
            require(None not in row and sum(row[1:-1]) == row[-1], f'P.{i} row {row[0]}')
        for col in range(1, len(table['AU'])):
            require(sum(table[s][col] for s in STATES) == table['AU'][col], f'P.{i} AU {col}')
            for s in STATES:
                regions = [r[col] for g,r in table.items() if g.startswith(s + ' - ')]
                require(sum(regions) == table[s][col], f'P.{i} {s} {col}')
    for g, row in t['4'].items():
        require(row[-1] == t['5'][g][-1] == t['6'][g][-1], f'Dwellings {g}')
    for s in STATES + ['AU']:
        require(t['9'][s][-1] == t['10'][s][-1], f'Need {s}')
        for col in (1,2):
            if t['1'][s][col] is not None:
                require(t['1'][s][col] == t['9'][s][col], f'P.1 vs P.9 {s}')
        require(t['2'][s][1] and ('3' not in t or t['3'][s][1] or x['date'] == START), s)
    delta = sum(t['2'][s][1] for s in STATES) - t['2']['AU'][1]
    x['fundingResidualAUD'] = delta
    if delta and prev:
        x['alerts'].append(f'P.2 state sum minus national AUD {delta}')
    require(abs(delta) <= 1, f'P.2 residual AUD {delta}')
    if prev:
        for s in STATES + ['AU']:
            checks = [('4', -1, .10 if s == 'AU' else .15), ('2',1,.20),
                      ('9',1,.15), ('9',2,.15), ('9',3,.15)]
            checks += [('5',j,.2) for j in range(1,7)]
            for i,j,limit in checks:
                a,b = prev['tables'][i][s][j],t[i][s][j]
                if abs(a-b) > max(10 if s != 'AU' else 0, a*limit):
                    x['alerts'].append(f'{s} P.{i} {SCHEMA[i]["columns"][j]} {a} -> {b}')


def run():
    records = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    if '--offline' not in sys.argv:
        acquire(records)
    require(list(records) == pd.date_range(START,max(records),freq='QE').strftime('%Y-%m-%d').tolist(), 'Quarter gap')
    series = []
    for key, meta in records.items():
        x = extract(key, meta)
        validate(x, series[-1] if series else None)
        series.append(x)
        print(key, x['alerts'])
        write(ROOT / 'history' / (key + '.json'), x)
    return series


