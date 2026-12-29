"""Verify deterministic publication from the committed data, without NDIA network access."""
import json
import subprocess
from pathlib import Path
from main import MANIFEST, ROOT, validate, require
from publish import generate
from social import generate_posts

series = []
for key, meta in json.loads(MANIFEST.read_text()).items():
    x = json.loads((ROOT/'history'/(key+'.json')).read_text())
    require(x['date'] == key and all(x[k]==v for k,v in meta.items()), key)
    alerts = x['alerts']
    x['alerts'] = [a for a in alerts if a.startswith('P.3 date/header mismatch:')]
    validate(x,series[-1] if series else None)
    require(alerts == x['alerts'], f'Unexpected alerts {key}')
    series.append(x)
generate(series)
generate_posts(json.loads(Path("src/data/sda-history.json").read_text()))
subprocess.run(['git','diff','--exit-code','--','src/data','public/llms.txt','data/sda'],check=True)
