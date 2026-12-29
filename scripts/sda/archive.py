"""Archive original public NDIA files below one selected SharePoint folder."""
import hashlib
import json
import os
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


def access_token(config):
    """Exchange a GitHub OIDC assertion for a short-lived Graph token."""
    from urllib.parse import urlencode
    from urllib.request import Request, urlopen
    from uuid import UUID

    url = os.environ['ACTIONS_ID_TOKEN_REQUEST_URL']
    url += ('&' if '?' in url else '?') + urlencode({'audience':'api://AzureADTokenExchange'})
    headers = {'Authorization': 'Bearer ' + os.environ['ACTIONS_ID_TOKEN_REQUEST_TOKEN']}
    with urlopen(Request(url, headers=headers), timeout=30) as reply:
        assertion = json.load(reply)['value']
    tenant = UUID(config['tenant'])
    data = urlencode({
        'client_id': str(UUID(config['client'])),
        'grant_type': 'client_credentials',
        'client_assertion_type':'urn:ietf:params:oauth:client-assertion-type:jwt-bearer',
        'client_assertion': assertion,
        'scope': 'https://graph.microsoft.com/.default'
    }).encode()
    with urlopen(f'https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token',
                 data, timeout=30) as reply:
        return json.load(reply)['access_token']


class Library:
    def __init__(self, config):
        self.token = access_token(config)
        self.drive = config['drive']
        self.root = config['folder']
        if not re.fullmatch(r'[\w!-]+', self.drive) or not re.fullmatch(r'[\w-]+', self.root):
            raise ValueError('Invalid library or folder ID')

    def graph(self, path, method='GET', data=None, content_type='application/json'):
        from urllib.request import Request, urlopen
        url = 'https://graph.microsoft.com/v1.0/drives/'+self.drive+'/items/'+path
        headers = {'Authorization':'Bearer '+self.token, 'Content-Type':content_type}
        with urlopen(Request(url, data, headers, method=method), timeout=90) as result:
            return json.load(result)

    def find(self, parent, name):
        from urllib.error import HTTPError
        from urllib.parse import quote
        try:
            return self.graph(parent+':/'+quote(name, safe=''))
        except HTTPError as error:
            if error.code != 404:
                raise
            return None

    def folder(self, parent, name, verify):
        item = self.find(parent, name)
        if item is None and not verify:
            payload = {'name':name, 'folder':{}, '@microsoft.graph.conflictBehavior':'fail'}
            item = self.graph(parent+'/children', 'POST', json.dumps(payload).encode())
        if not item or 'folder' not in item:
            raise ValueError('Missing archive directory')
        return item['id']

    def save(self, parent, name, data, verify):
        from urllib.parse import quote
        from urllib.request import urlopen
        item = self.find(parent, name)
        if not item and not verify:
            path = parent+':/'+quote(name, safe='')+':/content?@microsoft.graph.conflictBehavior=fail'
            self.graph(path, 'PUT', data, 'application/octet-stream')
            item = self.find(parent, name)
        if not item or 'file' not in item:
            raise ValueError('Missing archive file')
        # SharePoint may rewrite Office metadata. Only the ZIP is authoritative.
        if name.endswith('.xlsx'):
            return
        url = item['@microsoft.graph.downloadUrl']
        if not url.startswith('https://'):
            raise ValueError('Invalid download URL')
        # Never forward Graph credentials to the temporary download URL.
        with urlopen(url, timeout=90) as result:
            if result.read(len(data)+1) != data:
                raise ValueError('Archive verification failed')


def archive(verify=False):
    library = Library(json.loads(os.environ['SDA_SHAREPOINT']))
    if 'folder' not in library.graph(library.root):
        raise ValueError('Expected Supplement P folder')
    for year, folder, files in packages():
        parent = library.folder(library.root, year, verify)
        target = library.folder(parent, folder, verify)
        for name, data in files:
            library.save(target, name, data, verify)
        print('SharePoint verified', year, folder)
