"""Email the reviewer. SharePoint access stays outside GitHub Actions."""
import json
import os
import sys
from pathlib import Path
from urllib.request import Request, urlopen

env = os.environ


def changes(before, root=Path('data/sda')):
    if not before or not Path(before).is_file():
        return []
    previous = json.loads(Path(before).read_text())
    current = json.loads((root/'manifest.json').read_text())
    items = [dict(meta, date=day) for day, meta in current.items()
             if previous.get(day, {}).get('sha256') != meta['sha256']]
    items.extend(json.loads(p.read_text()) for p in sorted((root/'raw').glob('*.json')))
    return items


def notice(repo, run, pr, items):
    lines = []
    if items:
        lines.append('NDIA Supplement P: action required')
        for item in items:
            lines.extend(['', item['quarter']+' | '+item['date'], item['url'],
                          'Downloaded (UTC): '+item['downloaded'], 'SHA-256: '+item['sha256']])
        lines.extend(['', 'GitHub has not archived these files. Copy this notice into ChatGPT and ask:',
                      '“Archivá estos Supplement P en SharePoint, verificá el SHA-256 del Excel dentro del ZIP descargado y devolveme el enlace. Si el hash difiere, frená y avisame.”'])
    if pr:
        lines.extend(['', 'Review the pull request: '+pr,
                      'Confirm the archive, figures and Vercel preview before merging.',
                      'LinkedIn drafts after merge: '+repo+'/tree/main/data/sda/linkedin'])
    else:
        lines.extend(['', 'Update blocked. Check the run before publishing.'])
    lines.append('Run log: '+run)
    return '\n'.join(lines)


def notify():
    repo = f"{env['GITHUB_SERVER_URL']}/{env['GITHUB_REPOSITORY']}"
    url = repo + '/actions/runs/' + env['GITHUB_RUN_ID']
    pr = env.get('REVIEW_URL')
    try:
        items = changes(env.get('PREVIOUS_MANIFEST'))
    except (OSError, ValueError, KeyError):
        items = []
    subject = 'SDA Supplement P: ' + ('archive and review' if pr else 'update blocked')
    data = {'from':env['SDA_FROM'], 'to':[env['SDA_TO']], 'subject':subject,
            'text':notice(repo, url, pr, items)}
    req = Request('https://api.resend.com/emails', data=json.dumps(data).encode(),
                  headers={'Authorization':'Bearer '+env['RESEND_API_KEY_2'],
                           'Content-Type':'application/json', 'User-Agent':'SDAHC-Quarterly/1.0'})
    with urlopen(req, timeout=30):
        pass


if __name__ == '__main__':
    if sys.argv[1:] != ['notify']:
        sys.exit('Expected notify')
    try:
        notify()
    except Exception as e:
        sys.exit(f'Notification failed ({type(e).__name__}). Check service configuration.')
