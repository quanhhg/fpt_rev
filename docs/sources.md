# Source register and reproducibility

The frozen dataset contains **58 cumulative facts across 12 reporting periods (2023 Q1 to 2025 FY)**. Values are billion Vietnamese dong. `quarter=2` means January–June, `quarter=3` means January–September, and `quarter=4` means the full calendar year. These are not standalone quarters. Every row links to its source and carries the reporting vintage's availability date and extraction method.

`data/raw/sources.csv` registers 14 sources; `data/raw/disclosures.csv` stores one row per `(year, quarter, metric)`. The data is a small, manually audited public-disclosure snapshot, not customer-level records or an exhaustive accounting database. Python then automates cleaning, quarterly derivation, checks, exploratory summaries, question calculations, forecasts and exports. Initial fact verification and resolving new publication formats remain human review steps.

## What each metric means

| Metric | Meaning | Limitation |
|---|---|---|
| `domestic_revenue` | FPT management's Domestic IT Services segment revenue | Segment label; not a customer or product sales ledger |
| `domestic_pbt` | Domestic IT Services profit before tax | Not gross profit, net income or cash flow |
| `made_by_fpt_revenue` | Reported Made-by-FPT ecosystem revenue | No complete reconciliation to domestic revenue or proof of mutually exclusive product coverage |
| `group_revenue` | FPT group revenue in the selected earnings release | Original-release rounded management figures can differ from later audited figures |
| `global_revenue` | Global IT Services segment revenue | Cannot use global bookings/customer counts to diagnose domestic demand |

Missing Made-by-FPT observations in early 2023 remain absent. They are neither zeros nor estimates. No value was reconstructed by reversing a rounded growth percentage. The dataset does not contain individual customers, churn, project acceptance, service quality, units of output or stock returns.

## Sources and dates

Most facts come from FPT's official news releases or issuer-authored earnings documents. Some signed issuer documents are hosted by Vietstock or FinancialFilings. The Q1 2025 domestic PBT of 24 is a transparent exception: it comes from SSI's 23 April 2025 table reproducing FPT figures, corroborated by the issuer's Q1 presentation mirrored on Scribd. This row's method and source type explicitly identify that distinction.

The original Q1 2024 release is digitally signed and explicitly states publication on 22 April 2024. The official Vietnamese 9M2023 news page states 17 October 2023. These dates are directly established; no approximate date is substituted. The Q1/H1 2023 original disclosure dates are identified from dated issuer disclosure URLs. The English Q1 2023 document carries a stale 2022 heading despite reporting Q1 2023 in its body, so period identity is checked against the body and accompanying Q1 financial statement.

H1 2025 domestic PBT is **154**, directly shown on page 8 of the issuer's H1 results presentation. Subtracting rounded technology PBT 2,834 minus global PBT 2,681 produces 153, which is not the directly reported domestic figure. The direct PDF endpoint returned 404 when fetched, but the issuer PDF's indexed table was verified on 10 December 2026. Because its exact original publication day was not established, the dataset conservatively uses **2026-12-10 as its availability date**, with that qualification in `sources.csv`. This diagnostic profit observation is not an input to the historical revenue-only forecast; the H1 2025 revenue input comes from the independently dated 17 July 2025 official release.

For this project `published_on` operationally means **the date this selected source fact can safely be treated as available**, as qualified by `date_basis`. It is not the period end. When deriving a standalone quarter, availability is the later date of its two cumulative inputs.

## Reporting vintages and rounding

Keep original earnings-release values separate from later annual-report revisions. FY2024 domestic PBT is 460 in the original release and 461 in the later annual report. FY2025 domestic PBT is 416 in the January 2026 release and 440 in the 2025 annual report. The analysis includes the latter as a separately labelled sensitivity, not an overwrite. The annual-report comparison does not constitute a reconciliation of the difference.

Made-by-FPT also exhibits comparative-vintage differences: original Q1 2024 reported 498, whereas the Q1 2025 presentation shows 445 for its Q1 2024 comparator. Original FY2024 reported 2,267 whereas the later FY2025 annual-report comparator is 2,244. Therefore, do not claim an audited product contribution bridge or infer a clean quarterly product growth history from mixed comparisons. H1 analysis uses the disclosed H1 values of 942 and 1,148 and labels this as an ecosystem indicator.

Rounded segment totals may differ by 1 billion VND from a rounded combined total. Preserve direct figures instead of forcing sums to match. Quarterly values derived by subtracting two rounded cumulative figures have additional rounding uncertainty. Margins and percentage changes calculated from these figures need not exactly reproduce management's percentage labels.

## Rebuild and refresh

Run the offline structural audit from the repository root:

```bash
python scripts/check_sources.py
python run.py
```

The normal project build uses the frozen CSV and works without network access. The source audit checks unique fact keys, source references, URLs and availability dates and writes `reports/source_structure.json`.

Run a public-source refresh audit explicitly:

```bash
python scripts/check_sources.py --online
# Optional small check:
python scripts/check_sources.py --online --source-id FPT2025H1
```

The online command downloads the registered URLs with at most four concurrent requests, extracts HTML/PDF text, searches for metric and business-name anchors, and compares candidate values with the frozen rows. It writes `reports/source_refresh.json` (timestamps, retrieval results and SHA-256 hashes) and `reports/source_candidates.csv` (candidate values and review status). Original downloaded documents are kept only in the git-ignored `work/source-cache/` folder. The repository redistributes selected factual numbers and original analysis, not entire copyrighted reports.

A refresh exits with code **2** if any selected fact cannot be uniquely confirmed. This is an intentional stop for review, not a failure of the offline analysis. Scanned PDFs, removed issuer URLs, blocked mirror pages and changed wording all require review. A successful HTTP response or finding the same number somewhere on a page is insufficient: the checker requires a unique semantic anchor. It never silently replaces the curated snapshot. It does not discover new periods automatically, perform OCR, verify original signatures cryptographically or determine accounting restatements.

To add a period: locate a dated issuer disclosure, record the exact report scope and units, add a source row, audit each metric in its labelled table, append cumulative facts, and run both audits. Inspect candidate mismatches against the source before updating. Commit any revision as a separately explained reporting-vintage decision. To extend a forecast, first freeze a new decision date and prevent later facts and explanations from entering that training set.

## Primary provenance links

Use `sources.csv` for every selected URL. Useful cross-checks include:

- [Q1 2024 signed issuer release, mirrored](https://financialfilings.com/filings/cong-ty-co-phan-fpt/earnings-release/2024/46868534/)
- [Official 9M2023 announcement](https://fpt.com/vi/tin-tuc/ket-qua-kinh-doanh-9-thang)
- [Official H1 2025 announcement, 17 July](https://fpt.com/en/news/fpt-recorded-profit-before-tax-of-vnd-6-166-billion-representing-year-on-year-growth-of-18-5)
- [H1 2025 domestic segment table, page 8](https://fpt.com/-/media/project/fpt-corporation/fpt/ir/information-disclosures/year-report/2025/july/fpt_bc-kqkd-6m2025.pdf)
- [SSI Q1 2025 table reproducing FPT figures, page 2](https://ftp2.ssi.com.vn/Customers/GDDT/Analyst_Report/Company_Note/FPT_2025.04.23_SSIResearch.pdf)
- [FPT 2025 annual-report domestic segment sensitivity](https://bctn2025.fpt.com/en/business-performance-analysis/technology-sector/it-services-for-domestic-market/)
