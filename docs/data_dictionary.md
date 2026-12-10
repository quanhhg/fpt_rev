# Data dictionary

## Raw cumulative facts

One row represents a year, cumulative quarter and financial metric. Values are stored numerically in VND billion. Q2 means the six months ending June, Q3 means nine months, and Q4 means the full year.

| Field | Meaning |
|---|---|
| year | Financial year |
| quarter | Cumulative reporting quarter, 1 to 4 |
| metric | Stable metric identifier |
| value_vnd_bn | Published cumulative amount, or explicitly marked derived amount |
| source_id | Reference in the source register |
| published_on | Date this observation was publicly available |
| source_url | Original public disclosure URL |
| method | Extraction or derivation description |

## Metrics

| Identifier | Meaning |
|---|---|
| domestic_revenue | Revenue of Domestic IT Services on FPT's management-report basis |
| domestic_pbt | Profit before tax of Domestic IT Services on the same basis |
| made_by_fpt_revenue | Selected Made-by-FPT product-ecosystem indicator |
| group_revenue | FPT consolidated group revenue as disclosed in the selected release |
| global_revenue | Global IT Services revenue |

These indicators overlap. Do not sum group, domestic, global and Made-by-FPT figures. Differences between management segment reporting and statutory segment notes must be reconciled before combining them.

## Processed quarterly table

One row represents a standalone calendar quarter. Financial amounts are derived from adjacent cumulative facts. `quarter_end` is an ISO date. `period` is the human-readable year-quarter label.

| Field | Meaning |
|---|---|
| domestic_revenue_prior | Domestic revenue in the same quarter of the prior year |
| domestic_yoy_pct | 100 times current/prior matching-quarter revenue minus one |
| domestic_margin_pct | 100 times domestic PBT divided by domestic revenue |
| baseline_forecast | July 2025 same-quarter-last-year forecast, populated for Q3 and Q4 2025 |
| trend_forecast | Baseline multiplied by one plus recent median annual growth, without shrinkage |
| selected_forecast | Forecast using the shrinkage selected on earlier validation outcomes |

Percentage fields are already expressed as percentage points in the CSV, such as 4.5 for 4.5%. Applying a percentage display format that multiplies by 100 again would be incorrect. Tableau labels must respect that convention.

Blank values represent unavailable data or fields that do not apply to that quarter. They do not represent zero.

## Provenance and forecast validation

`quarterly_provenance.csv` retains the current and previous cumulative observations, both source IDs, both publication dates, the resulting quarterly value, and `available_on`, the later publication date required to calculate it.

`forecast_validation.csv` has one record for each historical origin, target and shrinkage factor. The two target horizons are scored separately and pooled for mean absolute error. Targets can overlap between adjacent origins. Therefore, the number of errors is not the number of independent events.

`forecasts.csv` contains the two H2 2025 outcomes and all three forecast comparisons. `analysis.json` includes the numerical findings, questions, evaluation metrics and validation summary used by the PDF guide and notebook.
