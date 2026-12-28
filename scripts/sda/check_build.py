import json
import re
from html import unescape
from pathlib import Path

dist = Path('dist/client')
current = json.loads(Path('src/data/sda-history.json').read_text())[-1]
for area, row in current['states'].items():
    routes = ['sda-statistics','research/national-snapshot'] if area == 'AU' else ['research/sda-market-'+area.lower()]
    for route in routes:
        page = unescape((dist/route/'index.html').read_text())
        for value in (current['url'],current['label'],f"{row['d']:,}",f"{row['p']:,}",f"{row['f']:,}"):
            assert value in page, (route,value)
        if route == 'sda-statistics':
            ld = re.search(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',page,re.S)[1]
            ds = next(x for x in json.loads(ld)['@graph'] if x.get('@type')=='Dataset')
            assert ds['temporalCoverage'].endswith(current['date'])
            assert ds['isBasedOn']['url']==current['url']
            llms=(dist/'llms.txt').read_text()
            assert current['url'] in llms and f"{row['d']:,}" in llms and current['label'] in llms
