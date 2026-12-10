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
    for script in ['dashboard.py','build_guide.py']:
        subprocess.run([sys.executable,str(ROOT/'scripts'/script)],check=True,cwd=ROOT)
    from pypdf import PdfReader
    guide=ROOT/'reports/FPT_project_guide.pdf'
    reader=PdfReader(guide)
    if len(reader.pages)<5 or not all(page.extract_text().strip() for page in reader.pages):
        raise ValueError('Guide contains missing or empty pages')
    sources=ROOT/'data/raw/disclosures.csv'
    manifest={'raw_sha256':hashlib.sha256(sources.read_bytes()).hexdigest(),
              'elapsed_seconds':round(time.perf_counter()-started,3),
              'guide_pages':len(reader.pages),'notebook_executed':not args.skip_notebook}
    from scripts.tableau_status import native_export_status
    manifest['native_tableau_export'] = native_export_status(ROOT)
    (ROOT/'reports/build_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Analysis, figures, Tableau package and guide rebuilt. See reports/ and tableau/.')


if __name__=='__main__':
    main()
