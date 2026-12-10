"""Audit a fixed public-disclosure snapshot; never overwrite verified historical facts.

Offline: referential and coverage checks. Online: bounded concurrent fetching,
semantic-anchor extraction, then comparison to the curated fact snapshot.
Downloaded documents stay under ignored work/; public outputs contain numbers,
hashes and statuses only. Failed or ambiguous extraction requires human review.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from io import BytesIO
import argparse
import csv
import hashlib
import json
import re
import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
NUMBER = r'([0-9]+(?:[,.][0-9]{3})*)'
# Patterns identify the business/metric before the value. A number's mere
# occurrence elsewhere in the document never verifies a row.
EN = {
 'group_revenue': [rf'FPT\s+(?:recorded|reported|achieved)\s+revenue\s+(?:of\s+)?(?:VND\s+)?{NUMBER}\s+billion'],
 'global_revenue': [rf'(?:global IT services?|Global IT Service)\s+(?:segment\s+)?revenue\s+(?:reached|of)\s+(?:VND\s+)?{NUMBER}\s+billion', rf'revenue from global IT services.{{0,90}}?reaching\s+VND\s+{NUMBER}\s+billion', rf'Global IT Services segment.{{0,130}}?reaching\s+VND\s+{NUMBER}\s+billion'],
 'domestic_revenue': [rf'domestic IT services(?:\s+segment)?\s+(?:(?:recorded|recording|reaching)\s+)?revenue\s+(?:of\s+)?(?:VND\s+)?{NUMBER}\s+billion', rf'domestic IT services segment.{{0,180}}?revenue and pre-tax profit of VND\s+{NUMBER}\s+billion'],
 'domestic_pbt': [rf'domestic IT services(?:\s+segment)?.{{0,220}}?(?:pre-tax profit|profit before tax)\s+(?:(?:declined|decreased|increased)\s+by\s+[0-9.]+%\s+to\s+|(?:of|reached|reaching)\s+)?(?:VND\s+)?{NUMBER}\s+billion'],
 'made_by_fpt_revenue': [rf'Made-by-FPT.{{0,180}}?(?:revenue\s+(?:reaching|of)\s+|generating\s+|revenue\s+)(?:VND\s+)?{NUMBER}\s+billion'],
}
VN = {
 'group_revenue': [rf'FPT\s+ghi nhận doanh thu\s+(?:đạt\s+)?{NUMBER}\s+tỷ'],
 'global_revenue': [rf'doanh thu\s+(?:mảng\s+|mạng\s+)?Dịch vụ CNTT\s+(?:tại\s+)?nước ngoài.{{0,65}}?(?:đạt\s+){NUMBER}\s+tỷ'],
 'domestic_revenue': [rf'(?:mảng |mạng )?Dịch vụ CNTT [Tt]rong nước.{{0,130}}?ghi nhận doanh thu\s+(?:đạt\s+)?{NUMBER}\s+tỷ'],
 'domestic_pbt': [rf'Dịch vụ CNTT [Tt]rong nước.{{0,250}}?LNTT\s+đạt\s+{NUMBER}\s+tỷ'],
 'made_by_fpt_revenue': [rf'Made-by-FPT.{{0,110}}?(?:ghi nhận doanh thu|mang lại)\s+{NUMBER}\s+tỷ'],
}
EN['global_revenue'].extend([
    rf'Global IT Services\s+reached VND\s+{NUMBER}\s+billion',
    rf'Global IT Services maintained.{{0,90}}?reaching VND\s+{NUMBER}\s+billion in revenue',
])
EN['domestic_revenue'].extend([
    rf'Domestic IT Services segment maintained revenue growth.{{0,55}}?reaching VND\s+{NUMBER}\s+billion',
    rf'Domestic IT Services segment, revenue was VND\s+{NUMBER}\s+billion',
])
EN['domestic_pbt'].append(rf'Domestic IT Services segment maintained.{{0,130}}?PBT of VND\s+{NUMBER}\s+billion')
EN['made_by_fpt_revenue'].append(rf'Made-by-FPT ecosystem brought in VND\s+{NUMBER}\s+billion in revenue')


def parse_candidates(text, metric, vietnamese=False):
    candidates = set()
    for pattern in (VN if vietnamese else EN)[metric]:
        for token in re.findall(pattern, text, flags=re.I):
            candidates.add(float(token.replace(',', '').replace('.', '')))
    return sorted(candidates)


def fetch(source):
    url = source['url']
    result = {'source_id': source['source_id'], 'url': url}
    try:
        response = requests.get(url, timeout=(10, 25), headers={'User-Agent': 'FPT-revenue-portfolio-source-audit/1.0'})
        response.raise_for_status()
        body = response.content
        result.update(http_status=response.status_code, sha256=hashlib.sha256(body).hexdigest(), bytes=len(body))
        pdf = body.startswith(b'%PDF')
        if pdf:
            reader = PdfReader(BytesIO(body))
            if source['source_id'] == 'FPT2025H1TABLE':
                text = reader.pages[7].extract_text()
            else:
                text = ' '.join(p.extract_text() or '' for p in reader.pages)
        else:
            soup = BeautifulSoup(body, 'html.parser')
            for tag in soup(['script', 'style', 'nav', 'footer']):
                tag.decompose()
            text = soup.get_text(' ', strip=True)
        text = re.sub(r'\s+', ' ', text)
        cache = ROOT/'work/source-cache'
        cache.mkdir(parents=True, exist_ok=True)
        (cache/(source['source_id'] + ('.pdf' if pdf else '.html'))).write_bytes(body)
        result.update(status='fetched', text=text)
    except Exception as exc:
        result.update(status='fetch_failed', error=f'{type(exc).__name__}: {exc}')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--online', action='store_true', help='Fetch registered sources; no fact replacement')
    parser.add_argument('--source-id', action='append', help='Limit online audit to specified source IDs')
    args = parser.parse_args()
    raw = list(csv.DictReader((ROOT/'data/raw/disclosures.csv').open()))
    sources = list(csv.DictReader((ROOT/'data/raw/sources.csv').open()))
    index = {s['source_id']: s for s in sources}
    assert len(index) == len(sources), 'Duplicate source_id'
    assert len({(r['year'], r['quarter'], r['metric']) for r in raw}) == len(raw), 'Duplicate fact key'
    for row in raw:
        source = index[row['source_id']]
        assert row['source_url'] == source['url'], 'Fact/source URL mismatch'
        assert row['published_on'] == source['published_on'], 'Fact/source date mismatch'
    selected = [s for s in sources if not args.source_id or s['source_id'] in args.source_id]
    if args.source_id and set(args.source_id) - set(index):
        raise ValueError('Unknown --source-id')
    report = {'checked_at_utc': datetime.now(timezone.utc).isoformat(), 'mode': 'online' if args.online else 'offline',
              'facts': len(raw), 'sources': len(sources), 'structural_checks': 'passed', 'source_results': []}
    candidates = []
    if args.online:
        with ThreadPoolExecutor(max_workers=4) as pool:
            downloaded = list(pool.map(fetch, selected))
        for result in downloaded:
            source = index[result['source_id']]
            text = result.pop('text', '')
            vietnamese = '/vi/' in source['url'] or 'kqkd' in source['url'] or source['source_id']=='FPT2024Q1' or 'tcbc' in source['url']
            source_rows = [r for r in raw if r['source_id'] == source['source_id']]
            for row in source_rows:
                matches = parse_candidates(text, row['metric'], vietnamese) if text else []
                unique = len(matches) == 1
                same = unique and matches[0] == float(row['value_vnd_bn'])
                status = 'matched_anchor' if same else ('different_value_review' if unique else 'unresolved_review')
                candidates.append({'source_id':row['source_id'], 'year':row['year'], 'quarter':row['quarter'],
                    'metric':row['metric'], 'snapshot_value':row['value_vnd_bn'],
                    'candidate_value':matches[0] if unique else '', 'candidate_count':len(matches),
                    'candidates':json.dumps(matches), 'status':status})
            report['source_results'].append(result)
        report['matched_facts'] = sum(r['status']=='matched_anchor' for r in candidates)
        report['review_required_facts'] = len(candidates) - report['matched_facts']
        report['all_selected_facts_matched'] = report['review_required_facts'] == 0
    out = ROOT/'reports'
    out.mkdir(exist_ok=True)
    report_name = 'source_refresh' if args.online else 'source_structure'
    (out/f'{report_name}.json').write_text(json.dumps(report,indent=2)+'\n')
    if candidates:
        with (out/'source_candidates.csv').open('w',newline='') as handle:
            writer = csv.DictWriter(handle,fieldnames=list(candidates[0]), lineterminator='\n')
            writer.writeheader();writer.writerows(candidates)
    print(json.dumps({k:v for k,v in report.items() if k!='source_results'},indent=2))
    # Any failure stops an unattended refresh. Frozen-snapshot analysis still works.
    if args.online and not report['all_selected_facts_matched']:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
