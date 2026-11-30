
"""Download and read the two bulk entry template formats."""
from datetime import date, datetime
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

from django.http import HttpResponse
from openpyxl import Workbook, load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from rest_framework.exceptions import ValidationError

MAX_ROWS = 500
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_EXPANDED_BYTES = 20 * 1024 * 1024


def download_template(kind, columns, file_format, rows=()):
    if file_format == 'xml':
        root = ET.Element(kind)
        for values in rows or ({},):
            row = ET.SubElement(root, 'row')
            for column in columns:
                ET.SubElement(row, column).text = str(values.get(column, ''))
        content = ET.tostring(root, encoding='utf-8', xml_declaration=True)
        response = HttpResponse(content, content_type='application/xml')
    elif file_format == 'xlsx':
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = kind
        sheet.append(columns)
        sheet.freeze_panes = 'A2'
        for values in rows:
            sheet.append([values.get(column) for column in columns])
        for cell in sheet[1]:
            sheet.column_dimensions[cell.column_letter].width = max(18, len(cell.value) + 4)
        for cells in sheet.iter_rows(min_row=2):
            for cell in cells:
                if isinstance(cell.value, str):
                    cell.data_type = 's'
        stream = BytesIO()
        workbook.save(stream)
        response = HttpResponse(stream.getvalue(), content_type=(
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        ))
    else:
        raise ValidationError({'file': 'Choose XLSX or XML.'})
    response['Content-Disposition'] = f'attachment; filename="{kind}.{file_format}"'
    return response


def read_batch(request, kind, columns):
    upload = request.FILES.get('file')
    if upload is None:
        rows = request.data.get('rows') if isinstance(request.data, dict) else None
        if not isinstance(rows, list) or len(rows) > MAX_ROWS or any(not isinstance(row, dict) for row in rows):
            raise ValidationError({'rows': f'Enter up to {MAX_ROWS} rows.'})
        rows = [(number, row) for number, row in enumerate(rows, start=1)
                if any(value not in (None, '') for value in row.values())]
    else:
        if upload.size > MAX_FILE_BYTES:
            raise ValidationError({'file': 'Choose a file no larger than 2 MB.'})
        try:
            suffix = Path(upload.name).suffix.lower()
            stream = BytesIO(upload.read())
            if suffix == '.xlsx':
                rows = read_xlsx(stream, columns)
            elif suffix == '.xml':
                rows = read_xml(stream, kind, columns)
            else:
                raise ValidationError({'file': 'Choose an XLSX or XML file.'})
        except (BadZipFile, InvalidFileException, ET.ParseError, UnicodeError, ValueError, KeyError, OSError, RuntimeError) as exc:
            raise ValidationError({'file': 'The file could not be read. Use a fresh BillTrack template.'}) from exc
    if not rows:
        raise ValidationError({'rows': 'Enter at least one row.'})
    for number, row in rows:
        if set(row) - set(columns) or any(isinstance(value, (dict, list, bool)) for value in row.values()):
            raise ValidationError({'rows': f'Row {number} contains an unknown column or invalid value.'})
    return rows


def read_xlsx(stream, columns):
    with ZipFile(stream) as archive:
        if sum(item.file_size for item in archive.infolist()) > MAX_EXPANDED_BYTES:
            raise ValidationError({'file': 'The expanded workbook is too large.'})
        for item in archive.infolist():
            # OOXML needs neither document type declarations nor custom entities.
            if item.filename.endswith(('.xml', '.rels')):
                data = archive.read(item)
                if b'\x00' in data or b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper():
                    raise ValidationError({'file': 'Use a standard XLSX workbook without XML declarations of entities.'})
    workbook = load_workbook(stream, read_only=True, keep_links=False)
    try:
        sheet = workbook.active
        if sheet.max_column and sheet.max_column > len(columns):
            raise ValidationError({'file': 'Use the columns in the downloaded template.'})
        iterator = sheet.iter_rows(max_col=len(columns) + 1)
        header = next(iterator, ())
        if [cell.value for cell in header] != [*columns, None]:
            raise ValidationError({'file': 'Use the headings from the downloaded template in the original order.'})
        rows = []
        for number, cells in enumerate(iterator, start=2):
            if number > MAX_ROWS + 1:
                raise ValidationError({'file': f'Use at most {MAX_ROWS} rows.'})
            if not any(cell.value is not None for cell in cells):
                continue
            if cells[-1].value is not None or any(cell.data_type in ('f', 'e') for cell in cells):
                raise ValidationError({'file': f'Row {number} must contain plain values in the template columns.'})
            values = [cell.value for cell in cells[:-1]]
            rows.append((number, {
                key: (value.date() if isinstance(value, datetime) else value).isoformat()
                if isinstance(value, date) else value
                for key, value in zip(columns, values) if value is not None
            }))
        return rows
    finally:
        workbook.close()


def read_xml(stream, kind, columns):
    source = stream.read().decode('utf-8-sig')
    if '\x00' in source or '<!DOCTYPE' in source.upper() or '<!ENTITY' in source.upper():
        raise ValidationError({'file': 'Use UTF-8 XML without document types or entities.'})
    root = ET.fromstring(source)
    if root.tag != kind or root.attrib or len(root) > MAX_ROWS:
        raise ValidationError({'file': f'Use the {kind} XML template with at most {MAX_ROWS} rows.'})
    rows = []
    for number, element in enumerate(root, start=1):
        fields = {field.tag: (field.text or '').strip() for field in element}
        if (element.tag != 'row' or element.attrib or len(fields) != len(element)
                or set(fields) - set(columns) or any(field.attrib or len(field) for field in element)):
            raise ValidationError({'file': f'Row {number} must use the fields in the downloaded XML template.'})
        if any(fields.values()):
            rows.append((number, fields))
    return rows
