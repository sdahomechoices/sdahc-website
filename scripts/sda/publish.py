"""Produce public data only through the last consecutive reviewed quarter."""
import json
import re
from pathlib import Path
import pandas as pd

from main import ROOT, STATES, SCHEMA, START, write, require

SITE = Path('src/data')


def summary(x):
    t = x['tables']
    states = {}
    for s in STATES + ['AU']:
        states[s] = dict(d=t['4'][s][-1], p=t['9'][s][1], f=t['2'][s][1],
                         r=t['3'][s][1] if '3' in t else None,
                         eligibleUnused=t['9'][s][2], pipeline=t['8'][s][-1],
                         designs=dict(zip(SCHEMA['5']['columns'][1:-1], t['5'][s][1:-1])))
    return {**{k:x[k] for k in ('date','label','quarter','url','paid','paidStatus')}, 'states':states}


def reviewed(series, reviews):
    approved = []
    for x in series:
        if x['alerts']:
            review = reviews.get(x['sha256'], {})
            if review.get('alerts') != x['alerts'] or not review.get('reason','').strip():
                break
        approved.append(x)
    return approved


def generate(series):
    approved = reviewed(series, json.loads((ROOT/'reviews.json').read_text()))
    require(approved, 'No verified baseline')
    rows = []
    report = ['## NDIA Supplement P', '', 'Date | Dwellings | SDA in use | Eligible, unused | Committed AUD | State sum minus AU (AUD)',
              '---|---:|---:|---:|---:|---:']
    for x in series:
        a = summary(x)['states']['AU']
        report.append(f"[{x['date']}]({x['url']}) | {a['d']} | {a['p']} | {a['eligibleUnused']} | {a['f']} | {x['fundingResidualAUD']}")
        for g,r in x['tables']['4'].items():
            rows.append([x['date'],g,r[-1],x['url'],f'Table P.4!F{r[0]}'])
    pd.DataFrame(rows,columns=['date','area','dwellings','source','cell']).to_csv(ROOT/'regional.csv',index=False)
    report += ['', '### Recorded deviations (see reviews.json for accepted observations)', '']
    for x in series:
        for alert in x['alerts']:
            report.append(f"- {x['date']} {alert}")
    report += ['', '### Editorial review', '',
               '- P.9 eligibility includes participants without funding. Check funding and utilisation claims in statistics, snapshot and executive summary.',
               '- March ACT P.3 says <20. The original state commentary says 12. Check provider rankings and SIL claims.',
               '- Check state commentary against the design mix, pipeline and provider counts. No payments series in these tables.',
               '- Check weekly enrolments and long-term growth independently. Net stock change is not gross enrolments.']
    for prev,x in zip(series,series[1:]):
        old,new = summary(prev)['states'],summary(x)['states']
        report += ['', f"### {x['quarter']} compared with {prev['quarter']}",'']
        for s in STATES + ['AU']:
            report.append(f"- {s}: " + ', '.join(f"{k} {old[s][k]} to {new[s][k] if new[s][k] is not None else 'unavailable'}" for k in ('d','p','eligibleUnused','f','r')))
        if new['ACT']['d'] < new['NT']['d']:
            report.append('- /research/sda-market-nt/ calls NT the smallest market. P.4 shows fewer dwellings in ACT.')
        if new['VIC']['p'] > new['NSW']['p']:
            report.append('- /research/sda-market-nsw/ claims the most active participants. P.9 shows more in use in VIC. Confirm which participant measure the claim refers to.')
        for metric in ('d','p','r'):
            if all(new[s][metric] is not None for s in STATES):
                winner = max(STATES,key=lambda s:new[s][metric])
                report.append(f'- Leader for {metric}: {winner}')
        if max(new['AU']['designs'],key=new['AU']['designs'].get) != 'High Physical Support':
            report.append('- National snapshot: HPS no longer leads.')
    latest = approved[-1]
    report += ['', 'd = enrolled dwellings, p = SDA in use, f = annualised commitments (AUD), r = active providers.',
               '', 'Public cutoff: ' + latest['date']]
    (ROOT/'review.md').write_text('\n'.join(report)+'\n')
    history = [summary(x) for x in approved]
    reviewed_on = json.loads((ROOT/"reviews.json").read_text()).get(latest["sha256"],{}).get("reviewed",latest["downloaded"][:10])
    dates = SITE / "page-dates.json"
    content = dates.read_text()
    for route in ["/", "/sda-statistics/", "/research/national-snapshot/"] + [f"/research/sda-market-{s.lower()}/" for s in STATES]:
        content = re.sub(f'"{route}": "[0-9-]+"', lambda m: max(m[0], f'"{route}": "{reviewed_on}"'), content)
    dates.write_text(content)
    write(SITE/'sda-history.json', history)
    states = json.loads((SITE/'sda-states.json').read_text())
    for state,item in states.items():
        values = history[-1]['states']['AU' if state=='NATIONAL' else state]
        item.update({k:values[k] for k in ('d','p','f','r')})
    write(SITE/'sda-states.json',states)
    regions = {}
    for s in STATES:
        regions[s] = sorted([[g[len(s)+3:],r[-1]] for g,r in latest['tables']['4'].items()
                             if g.startswith(s+' - ')],key=lambda r:-r[1])
    write(SITE/'sda-regions.json',regions)
    llms = Path('public/llms.txt')
    replacement = f"Australia had {states['NATIONAL']['d']:,} enrolled SDA dwellings as at {latest['label']} (NDIA, {latest['quarter']}) [Supplement P, Table P.4]({latest['url']})"
    content,n = re.subn(r'Australia had [\d,]+ enrolled SDA dwellings as at [^\n]+',replacement,llms.read_text())
    require(n==1,'llms anchor changed')
    llms.write_text(content)
    return len(approved) == len(series)
