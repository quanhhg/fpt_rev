"""Check whether the saved native Tableau export matches the current workbook."""
import csv
import hashlib
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path


DASHBOARD_CSV = 'tableau/Data/dashboard_data.csv'


def dashboard_values_sha256(path):
    """Hash the chart inputs at nine decimal places to absorb float serialization noise."""
    fields = ['Period', 'Year', 'Metric', 'Value']
    rows = []
    try:
        with path.open(encoding='utf-8', newline='') as stream:
            reader = csv.reader(stream, strict=True)
            if next(reader, None) != fields:
                return None
            for period, year, metric, text in reader:
                value = Decimal(text)
                if not value.is_finite():
                    return None
                rounded = value.quantize(Decimal('0.000000001'))
                rows.append([period, year, metric, format(rounded or Decimal('0.000000000'), 'f')])
    except (OSError, UnicodeError, csv.Error, ValueError, InvalidOperation):
        return None
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode('utf-8')).hexdigest()


def native_export_status(root):
    root = Path(root)
    record_path = root / 'reports/tableau_validation.json'
    if not record_path.exists():
        return {'current': False, 'reason': 'No native export validation record'}
    record = json.loads(record_path.read_text())
    mismatches = []
    for name, expected in record['sha256'].items():
        path = root / name
        if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == expected:
            continue
        verified_values = record.get('dashboard_values_sha256')
        if name == DASHBOARD_CSV and verified_values and dashboard_values_sha256(path) == verified_values:
            continue
        mismatches.append(name)
    native_pdf = 'reports/FPT_dashboard.pdf'
    if not mismatches:
        reason = 'Native export matches the checked workbook and data'
    elif mismatches == [native_pdf] and not (root / native_pdf).exists():
        reason = 'Native Tableau PDF is unavailable locally. Export it from Tableau Desktop.'
    else:
        reason = 'Reopen the workbook in Tableau and repeat native export and verification'
    return {'current': not mismatches, 'verified_on': record['verified_on'],
            'mismatched_files': mismatches, 'reason': reason}
