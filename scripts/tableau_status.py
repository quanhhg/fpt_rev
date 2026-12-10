"""Check whether the saved native Tableau export matches the current workbook."""
from pathlib import Path
import hashlib
import json


def native_export_status(root):
    root = Path(root)
    record_path = root / 'reports/tableau_validation.json'
    if not record_path.exists():
        return {'current': False, 'reason': 'No native export validation record'}
    record = json.loads(record_path.read_text())
    mismatches = []
    for name, expected in record['sha256'].items():
        path = root / name
        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            mismatches.append(name)
    return {'current': not mismatches, 'verified_on': record['verified_on'],
            'mismatched_files': mismatches,
            'reason': 'Native export matches the checked workbook and data' if not mismatches
                      else 'Reopen the workbook in Tableau and repeat native export and verification'}
