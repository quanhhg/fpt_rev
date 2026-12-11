# FPT Domestic IT revenue investigation

This project investigates the H1 2025 revenue dip in FPT Corporation's Domestic IT Services business, the subsequent recovery, and whether that recovery could have been anticipated with information available on 17 July 2025.

The main decision is which delivery, demand and profitability questions management should investigate immediately. A smaller historical forecast experiment tests whether recent growth information improves on the same-quarter-last-year benchmark.

<!-- RESULTS START -->
## Main findings

- H1 Domestic IT revenue declined **45 billion VND (1.28%)**. Q2 revenue fell **7.68%** year over year.
- Q4 accounted for **87.3%** of the H2 revenue increase.
- FY revenue grew **11.5%**, while original-release PBT margin moved from **5.64% to 4.57%**. The annual-report revision gives **4.84%**.
- The validation-selected forecast reduced H2 MAE by only **1.27%** versus the seasonal baseline. Both underestimated the rebound. Ten training quarters and two test quarters limit the conclusion.

<!-- RESULTS END -->

## Questions

1. How large was the decline in VND and percentage terms, and which quarter contributed to it?
2. How much did Domestic IT contribute to FPT's overall revenue growth?
3. Did selected product indicators weaken alongside the broader segment?
4. Did the revenue rebound restore the segment's profit margin?
5. Which driver explanations fit the evidence, and what additional data would distinguish them?
6. Could a simple forecast using the July information set anticipate H2 revenue more accurately than a seasonal baseline?
7. What can public disclosures establish about shareholder-relevant profitability, customers and delivered output?

## Read the results

- [Computed findings and recommendation](reports/findings.md)
- [Verified Tableau packaged workbook](tableau/FPT_revenue.twbx) — [native validation details](tableau/README.md)
- [Executed analysis notebook](notebooks/FPT_analysis.ipynb)
- [Driver evidence and reporting revisions](docs/driver_evidence.md)

![Dashboard exported from Tableau Desktop](reports/figures/tableau_native_preview.png)

## Reproduce

Use Python 3.12 or later. From a terminal in the cloned repository:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

On Windows, activate with `.venv\Scripts\activate` before the installation command. The default build reads the checked-in public-data snapshot and works without contacting FPT. Run `python run.py --skip-notebook` when a Jupyter kernel cannot be launched in a restricted environment. This still rebuilds the analysis, figures, Tableau package and guide.

The build writes the PDF guide (`reports/FPT_project_guide.pdf`) and the printable dashboard (`reports/FPT_dashboard_portable.pdf`). Git ignores PDF files. The GitHub Actions workflow executes the full build on pushes and on manual dispatch, then uploads the resulting artifacts. It rebuilds the fixed historical case rather than silently appending new fiscal periods.

The native Tableau PDF was exported through Tableau Desktop and visually verified on 10 December 2026. The Year filter was tested and reset to All. To create the native PDF locally, export from Tableau Desktop to `reports/FPT_dashboard.pdf`. The build manifest checks the validation hashes and reports whether the native export is present and matches the verified files. See the [Tableau delivery notes](tableau/README.md) for the checks and export steps.

## Data flow

The initial fact snapshot was researched and checked manually. The source audit can download the registered pages, extract values near metric-specific text anchors and compare them with that snapshot:

```bash
python scripts/check_sources.py --online
```

Failed downloads, changed values and ambiguous extraction produce review flags and a nonzero exit code. This protects the historical case from silent changes. The command saves candidates and audit results in `reports/`, and downloaded source documents under ignored `work/`. Source hosting and publication-date qualifications are recorded in [the source notes](docs/sources.md).

```text
Official disclosures + publication dates
    -> checked cumulative source facts
    -> validated adjacent-quarter differences + source lineage
    -> quarterly EDA + revenue/profit bridges
    -> July information set + earlier forecast validation
    -> H2 forecast evaluation
    -> computed findings + notebook + Tableau + guide
```

All monetary facts use VND billion. `data/raw/disclosures.csv` contains cumulative observations. `data/processed/quarterly.csv` contains standalone quarters. Product-ecosystem indicators are stored separately because their overlap with other reported categories requires checking.

`data/processed/quarterly_provenance.csv` retains both source observations and the latest publication date required for each derived quarter. The forecast includes a quarter only when its required facts were available by the cutoff.

## Algorithms and safeguards

- A keyed join pairs each cumulative observation with the immediately preceding quarter of the same year. Missing adjacent data remains missing. This prevents accidentally treating a six-month sum as one quarter.
- Year-over-year comparisons use matching calendar quarters. Group-growth contribution equals the Domestic IT absolute revenue change divided by prior-year group revenue.
- The PBT bridge allocates the change exactly between a revenue effect and a margin effect using average endpoint margins and revenues. The two effects sum to the observed PBT change. They describe arithmetic contributions and do not isolate operational causes.
- The forecast multiplies last year's matching quarter by `1 + alpha * g`, where `g` is the median of up to four recent annual growth rates. A small fixed grid of shrinkage factors is compared on earlier rolling two-quarter forecast origins. Ties favor the smaller adjustment.
- H2 2025 is used only for final scoring. The seasonal baseline, full growth adjustment and validation-selected result are all disclosed. MAE is in VND billion. WAPE is the sum of absolute errors divided by the sum of actual revenue.
- `scripts/checks.py` verifies that missing adjacent reports do not create false quarter values and that changing H2 outcomes cannot alter forecasts or the selected shrinkage factor.

Keyed operations and a fixed small parameter grid keep execution inexpensive. The important optimization is limiting model flexibility with a short time series. A complex model search on two held-out outcomes would make the comparison unreliable.

## Evidence boundaries

This is a retrospective project designed after the recovery was known. It is an honest historical simulation rather than a preregistered forecast. A few validation origins and two H2 targets do not establish general predictive reliability.

Public data does not contain comprehensive customer churn, project milestones or product-level sales. `docs/driver_evidence.md` records management and analyst explanations and the internal records needed to investigate them. Stock-price effects require a separate event study and cannot be attributed to this segment using aggregate earnings announcements alone.

The dataset uses original management-release values. The guide and findings also discuss the later FY2025 PBT revision. No statistical prediction intervals are inferred from this tiny sample.

## Main files

| File | Purpose |
|---|---|
| `scripts/analyze.py` | Validation, quarterly conversion, diagnosis and forecast evaluation |
| `scripts/eda.py` | EDA chart and executed notebook generation |
| `scripts/checks.py` | Reporting-gap and forecast-leakage regression checks |
| `scripts/dashboard.py` | Tableau workbook and dashboard generation |
| `scripts/build_guide.py` | PDF guide generation |
| `reports/analysis.json` | Machine-readable findings shared by the deliverables |

## Sources and methodology

Financial source URLs accompany the raw facts and source register. FPT owns its source disclosures. This repository contains extracted factual observations with attribution. Interpretation and generated analysis are independent of FPT.

Forecast methodology follows the baseline and chronological evaluation principles in [Forecasting: Principles and Practice](https://otexts.com/fpp3/toolbox.html).
