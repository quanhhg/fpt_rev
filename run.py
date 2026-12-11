"""Rebuild all analytical deliverables from the checked-in public-data snapshot."""
from pathlib import Path
import argparse
import os
import subprocess
import sys
import time
import json
import hashlib

ROOT=Path(__file__).resolve().parent


def count_pdf_pages(path, minimum_pages):
    from pypdf import PdfReader

    pages = PdfReader(path).pages
    if len(pages) < minimum_pages or not all(page.extract_text().strip() for page in pages):
        raise ValueError(f'{path.name} contains missing or empty pages')
    return len(pages)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skip-notebook',action='store_true',help='Build charts without executing the notebook')
    args=parser.parse_args()
    os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'work/matplotlib'))
    started=time.perf_counter()
    subprocess.run([sys.executable,str(ROOT/'scripts/check_sources.py')],check=True,cwd=ROOT)
    subprocess.run([sys.executable,str(ROOT/'scripts/analyze.py')],check=True,cwd=ROOT)
    subprocess.run([sys.executable,str(ROOT/'scripts/checks.py')],check=True,cwd=ROOT)
    if args.skip_notebook:
        from scripts.eda import charts
        charts()
    else:
        subprocess.run([sys.executable,str(ROOT/'scripts/eda.py')],check=True,cwd=ROOT)
    for script in ['dashboard.py', 'build_report.py', 'build_guide.py']:
        subprocess.run([sys.executable,str(ROOT/'scripts'/script)],check=True,cwd=ROOT)
    guide_pages = count_pdf_pages(ROOT / 'reports/FPT_project_guide.pdf', minimum_pages=5)
    report_pages = count_pdf_pages(ROOT / 'reports/FPT_project_report.pdf', minimum_pages=5)
    sources=ROOT/'data/raw/disclosures.csv'
    manifest={'raw_sha256':hashlib.sha256(sources.read_bytes()).hexdigest(),
              'elapsed_seconds':round(time.perf_counter()-started,3),
              'guide_pages':guide_pages, 'report_pages':report_pages,
              'notebook_executed':not args.skip_notebook}
    from scripts.tableau_status import native_export_status
    manifest['native_tableau_export'] = native_export_status(ROOT)
    (ROOT/'reports/build_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Analysis, figures, Tableau package, report and guide rebuilt. See reports/ and tableau/.')


if __name__=='__main__':
    main()
