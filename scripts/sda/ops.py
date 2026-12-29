"""Private, content-addressed archival and transactional run notifications."""
import os
import sys
import json
import hashlib
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

env = os.environ


def archive():
    # Private Azure Blob container with a create-only SAS, no list/read/delete.
    base, sas = env['SDA_ARCHIVE_SAS'].split('?',1)
    if not base.startswith('https://') or not sas:
        raise ValueError('Missing private archive SAS')
    for p in Path('data/sda/raw').glob('*.xlsx'):
        data = p.read_bytes()
        if hashlib.sha256(data).hexdigest() != p.stem:
            raise ValueError('Archive digest mismatch')
        req = Request(base.rstrip('/')+'/'+p.name+'?'+sas, data=data, method='PUT',
                      headers={'x-ms-blob-type':'BlockBlob','If-None-Match':'*'})
        try:
            with urlopen(req, timeout=60):
                pass
        except HTTPError as e:
            if e.headers.get('x-ms-error-code') not in ('BlobAlreadyExists','ConditionNotMet'):
                raise RuntimeError(f'Archive HTTP {e.code}') from None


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
        {'archive':archive,'notify':notify}[sys.argv[1]]()
    except Exception as e:
        sys.exit(f'{sys.argv[1]} failed ({type(e).__name__}). Check service configuration.')
