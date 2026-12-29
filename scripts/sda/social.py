"""Create upload-ready LinkedIn drafts from the reviewed public series only."""
import json
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

COLOURS = dict(re.findall(r'--([\w-]+):\s*(#[0-9A-Fa-f]{6})', Path('src/styles/tokens.css').read_text()))
OUT = Path('data/sda/linkedin')


def chart(path, quarter, table, title, metric, subtitle, bars):
    img = Image.new('RGB', (1080, 1350), COLOURS['navy'])
    draw = ImageDraw.Draw(img)

    def label(x, y, value, size, colour='white', bold=False, anchor='lt'):
        font = ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf', size)
        left, _, right, _ = draw.textbbox((x,y), value, font=font, anchor=anchor)
        if left < 0 or right > img.width:
            raise ValueError(f'LinkedIn label overflow: {value}')
        draw.text((x,y), value, font=font, anchor=anchor, fill=COLOURS[colour])

    label(64,65,'SDA HOME CHOICES',31,'ice',True)
    label(1016,65,quarter['quarter'],30,'pale',anchor='rt')
    draw.line((64,132,1016,132),fill=COLOURS['slate'],width=2)
    label(64,186,title,48,bold=True)
    label(56,283,metric,134,'ice',True)
    label(64,458,subtitle,34)
    peak = max(bars.values())
    for i,(name, value) in enumerate(bars.items()):
        y = 602 + i * (540 // (len(bars)-1))
        label(64,y,name,28)
        label(1016,y,f'{value:,}',29,bold=True,anchor='rt')
        draw.rectangle((64,y+43,1016,y+56),fill=COLOURS['mapfill'])
        if value:
            draw.rectangle((64,y+43,64+round(952*value/peak),y+56),fill=COLOURS['sky' if i else 'ice'])
    label(64,1264,f'NDIA Supplement P  /  Table {table}  /  {quarter["label"]}',27,'pale')
    img.save(path)


def generate_posts(history):
    for prev, current in zip(history,history[1:]):
        dest = OUT / current['date']
        # Do not rewrite previous campaigns on runners with different font rasterisers.
        if all((dest/(slug+ext)).is_file() for slug in ('01-stock','02-design')
               for ext in ('.png','.txt','-alt.txt')):
            continue
        dest.mkdir(parents=True,exist_ok=True)
        row = current['states']['AU']
        count = row['d']
        old = prev['states']['AU']['d']
        diff = count-old
        change = f'{abs(diff):,} {"more" if diff>0 else "fewer"}' if diff else 'the same number of'
        states = {s:v['d'] for s,v in current['states'].items() if s!='AU'}
        states = dict(sorted(states.items(), key=lambda item:-item[1]))
        designs = dict(sorted(row['designs'].items(), key=lambda item:-item[1]))
        if sum(states.values()) != count or sum(designs.values()) != count:
            raise ValueError('LinkedIn totals differ from national stock')
        hps = designs['High Physical Support']
        date = current['label']
        previous = prev['label']
        cards = [
            ('01-stock','P.4','Enrolled SDA dwellings',f'{count:,}',f'Australia  /  {date}',states,
             f"""🏠 Australia had {change} enrolled SDA dwellings at {date} compared with {previous}.

📊 The national total moved from {old:,} to {count:,} ({diff/old:+.1%}). That change measures the net movement in enrolled stock. The figures don’t tell us how many homes were vacant or available to move into.

The chart shows the breakdown across all eight states and territories."""),
            ('02-design','P.5','SDA by design category',f'{100*hps/count:.1f}%',f'High Physical Support  /  {hps:,} of {count:,} dwellings',designs,
             f"""🏡 What share of Australia’s enrolled SDA dwellings falls into the High Physical Support category?

At {date}, the NDIA recorded {hps:,} High Physical Support dwellings out of {count:,} nationally. That’s {100*hps/count:.1f}% of enrolled stock.

🔎 The chart breaks down all six categories, including {designs['Multi-Design Category']:,} dwellings reported separately under Multi-Design Category. Each dwelling is counted once.""")
        ]
        for slug,table,title,metric,subtitle,bars,body in cards:
            chart(dest/(slug+'.png'),current,table,title,metric,subtitle,bars)
            sources = f"Source: NDIA Supplement P, Table {table}, {date}\n{current['url']}"
            if table == 'P.4':
                sources += f"\nComparison: {previous}\n{prev['url']}"
            post = body+'\n\n'+sources+'\n\nSDA Home Choices Research\nhttps://sdahomechoices.com.au/sda-statistics/\n\n#SDA #SpecialistDisabilityAccommodation #NDIS\n'
            (dest/(slug+'.txt')).write_text(post)
            alt = f'{title}, Australia, {date}. {metric}. {subtitle}. '+', '.join(f'{k} {v:,}' for k,v in bars.items())+'.'
            (dest/(slug+'-alt.txt')).write_text(alt+'\n')
    gallery(history)


def gallery(history):
    """A stable GitHub entry point for campaigns on main and PR branches."""
    lines = ['# SDA Home Choices | LinkedIn', '',
             'Review the figures against the [quarterly report](../review.md) before posting. '
             'Use the text file for the caption and the alt text file for the image description. '
             'Nothing here posts automatically.', '']
    for item in reversed(history[1:]):
        date = item['date']
        lines += [f"## {item['label']} ({item['quarter']})", '',
                  f"[NDIA Supplement P]({item['url']})", '',
                  '| Enrolled dwellings | Design categories |', '|---|---|']
        cards = []
        for slug in ('01-stock','02-design'):
            base = f'{date}/{slug}'
            alt = (OUT/(base+'-alt.txt')).read_text().strip()
            cards.append((f'![{alt}]({base}.png)',
                          f'[Post text]({base}.txt) · [PNG]({base}.png?raw=true) · [Alt text]({base}-alt.txt)'))
        lines.extend('| '+' | '.join(row)+' |' for row in zip(*cards))
        lines.append('')
    (OUT/'README.md').write_text('\n'.join(lines))


if __name__ == '__main__':
    generate_posts(json.loads(Path('src/data/sda-history.json').read_text()))
