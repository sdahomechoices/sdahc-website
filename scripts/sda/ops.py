"""Private, content-addressed archival and transactional run notifications."""
import os
import sys
import json
from archive import archive
from urllib.request import Request, urlopen


env = os.environ


def notify():
    url = f"{env['GITHUB_SERVER_URL']}/{env['GITHUB_REPOSITORY']}/actions/runs/{env['GITHUB_RUN_ID']}"
    repo = f"{env['GITHUB_SERVER_URL']}/{env['GITHUB_REPOSITORY']}"
    pr = env.get('REVIEW_URL')
    message = 'Review the run log: '+url
    if pr:
        message = ('Open the pull request: '+pr+'\nCheck the figures and Vercel preview before merging.\n'
                   'LinkedIn drafts after merge: '+repo+'/tree/main/data/sda/linkedin\n\n'+message)
    data = {'from': env['SDA_FROM'], 'to':[env['SDA_TO']],
            'subject':'SDA quarterly data: '+env['RESULT'], 'text':message}
    req = Request('https://api.resend.com/emails',data=json.dumps(data).encode(),
                  headers={'Authorization':'Bearer '+env['RESEND_API_KEY_2'],'Content-Type':'application/json'})
    with urlopen(req,timeout=30):
        pass


if __name__ == '__main__':
    try:
        {'archive':archive,'verify':lambda: archive(verify=True),'notify':notify}[sys.argv[1]]()
    except Exception as e:
        sys.exit(f'{sys.argv[1]} failed ({type(e).__name__}). Check service configuration.')
