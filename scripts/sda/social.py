"""Prepare text-only Australian English LinkedIn drafts for human review."""
import json
from pathlib import Path

OUT = Path('data/sda/linkedin')


def generate_posts(history):
    index = ['# LinkedIn | SDA Home Choices', '',
             'Copy the text from the linked files after checking the published figures. '
             'Posting is manual.', '']
    for prev, current in zip(history, history[1:]):
        dest = OUT / current['date']
        dest.mkdir(parents=True, exist_ok=True)
        row = current['states']['AU']
        count = row['d']
        old = prev['states']['AU']['d']
        diff = count - old
        if not count or not old or sum(row['designs'].values()) != count:
            raise ValueError('Check dwelling totals before drafting posts')
        hps = row['designs']['High Physical Support']
        date = current['label']
        previous = prev['label']
        change = (f'{abs(diff):,} {"more" if diff > 0 else "fewer"} than at {previous}'
                  if diff else f'unchanged from {previous}')
        posts = {
            '01-stock': f"""🏠 Australia had {count:,} enrolled SDA dwellings at {date}, {change}.

📊 That’s a quarterly change of {diff/old:+.1%} from {old:,} dwellings.

🔎 What does this tell us about availability? The NDIA counts enrolled dwellings. To understand what’s available to move into, we’d also need local vacancy data.

📌 NDIA Supplement P, Table P.4
{date}  {current['url']}
{previous}  {prev['url']}""",
            '02-design': f"""🏡 What share of Australia’s enrolled SDA dwellings falls into the High Physical Support category?

📊 At {date}, the NDIA recorded {hps:,} High Physical Support dwellings out of {count:,} nationally. That’s {hps/count:.1%} of enrolled stock.

🔎 The NDIA lists another {row['designs']['Multi-Design Category']:,} dwellings under Multi-Design Category. These are counted separately from the High Physical Support figure.

📌 NDIA Supplement P, Table P.5, {date}
{current['url']}"""
        }
        for slug, body in posts.items():
            (dest / (slug+'.txt')).write_text(body + '\n\nSDA Home Choices Research\n'
                'https://sdahomechoices.com.au/sda-statistics/\n\n'
                '#SDA #SpecialistDisabilityAccommodation #NDIS\n', encoding='utf-8')
        index.insert(4, f"- **{date}** · [Enrolled dwellings]({dest.name}/01-stock.txt) · "
                        f"[Design categories]({dest.name}/02-design.txt)")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'README.md').write_text('\n'.join(index)+'\n', encoding='utf-8')


if __name__ == '__main__':
    generate_posts(json.loads(Path('src/data/sda-history.json').read_text()))
