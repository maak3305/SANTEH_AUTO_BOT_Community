"""Local spreadsheet adapters. The core Catalog validates every record."""
import csv
import io
import json
from pathlib import Path
from zipfile import ZipFile, BadZipFile

MAX_ROWS = 1000
MAX_CATALOG_BYTES = 2 * 1024 * 1024


def table(rows):
    header = next(rows, ())
    if (not {'id', 'title'}.issubset(header) or len(header) > 32
            or len(set(header)) != len(header) or not all(isinstance(k, str) and k for k in header)):
        raise ValueError('Invalid headers. Include id and title once each.')
    records = []
    for index, row in enumerate(rows):
        if index >= MAX_ROWS or len(row) != len(header):
            raise ValueError('Too many rows or wrong column count')
        if any(v not in (None, '') for v in row):
            records.append({k: v for k, v in zip(header, row) if v not in (None, '')})
    return records


def excel(raw):
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise ValueError('Install requirements-excel.txt for XLSX') from None
    stream = io.BytesIO(raw)
    try:
        with ZipFile(stream) as archive:
            if len(archive.filelist) > 128 or sum(f.file_size for f in archive.filelist) > 8 * MAX_CATALOG_BYTES:
                raise ValueError('Workbook too large')
        book = load_workbook(stream, read_only=True, keep_links=False)
        try:
            sheet = book.worksheets[0]
            if not sheet.max_column or sheet.max_column > 32 or (sheet.max_row or 0) > MAX_ROWS + 1:
                raise ValueError('Invalid worksheet dimensions')

            def values():
                for cells in sheet.rows:
                    if any(c.data_type in ('f', 'e') for c in cells):
                        raise ValueError('Use plain values, without formulas or cell errors')
                    yield tuple(c.value for c in cells)

            return table(values())
        finally:
            book.close()
    except (BadZipFile, KeyError, IndexError, OSError, TypeError, SyntaxError):
        raise ValueError('Invalid XLSX workbook') from None


def read_rows(path):
    path = Path(path)
    with path.open('rb') as stream:
        raw = stream.read(MAX_CATALOG_BYTES + 1)
    if len(raw) > MAX_CATALOG_BYTES:
        raise ValueError('Catalog exceeds 2 MiB')
    if path.suffix.lower() == '.csv':
        try:
            return table(csv.reader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True))
        except csv.Error:
            raise ValueError('Invalid CSV') from None
    if path.suffix.lower() == '.xlsx':
        return excel(raw)
    return json.loads(raw)
