from io import BytesIO
from zipfile import ZipFile
from openpyxl import load_workbook


def workbook(path):
    # openpyxl expects Transitional namespaces. Adapt Strict XML in memory only.
    stream = BytesIO()
    with ZipFile(path) as src, ZipFile(stream, 'w') as dst:
        if sum(x.file_size for x in src.infolist()) > 150_000_000:
            raise ValueError('Oversize workbook')
        for name in src.namelist():
            body = src.read(name)
            if name.endswith(('.xml', '.rels')):
                for ns in ('spreadsheetml', 'officeDocument', 'drawingml'):
                    body = body.replace(f'http://purl.oclc.org/ooxml/{ns}/'.encode(),
                                        f'http://schemas.openxmlformats.org/{ns}/2006/'.encode())
            dst.writestr(name, body)
    return load_workbook(stream, read_only=True, data_only=True)
