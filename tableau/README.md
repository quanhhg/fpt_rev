# Tableau workbook — native visual verification pending

`FPT_revenue.twbx` is a generated Tableau workbook draft containing the data file
`Data/dashboard_data.csv`. The XML workbook is also supplied as `FPT_revenue.twb`.
Run `python scripts/dashboard.py` from the repository to rebuild these files and
the separate Python-rendered `reports/FPT_dashboard_portable.pdf`.

## Contents and intended interaction

The `FPT revenue investigation` dashboard contains four worksheets:

| Worksheet | Metric | Units |
|---|---|---|
| Quarterly revenue | Domestic IT revenue | VND billion |
| Year over year growth | Same-quarter revenue change | Percent |
| Profitability | Domestic IT pre-tax profit / revenue | Percent |
| Historical forecast | Actual, seasonal baseline and selected forecast | VND billion |

The dashboard's Year selector is intended to affect **Quarterly revenue only**.
Each worksheet has its own Year filter. The forecast view contains Q3 and Q4 2025
and a three-series color legend. Native selection, tooltips, filter behavior and
final layout have not been visually verified.

## Native validation performed on 10 December 2026

Validation used Tableau Desktop 2026.2 for Apple silicon. The first generated
revision failed Tableau's XML schema checks. Those errors were corrected in the
generator. A subsequent revision passed workbook and datasource parsing but
Tableau quit with an unexpected-error dialog. A final revision added complete
worksheet card definitions, corrected filter-card `param` attributes, added the
dashboard layout root, explicit viewpoints and a forecast legend.

For that final revision, Tableau's local log recorded
`end-workbook-parser.parse` and `end-workspace.load-workbook` with `rk=ok`.
This establishes a successful native loading operation in the log, **not a
verified rendered dashboard**. Computer-use screenshot capture repeatedly failed
with ScreenCaptureKit invalid-parameter errors, and the accessible app window
remained a blank Book2 start page after rebinding. No usable native screenshot,
filter-interaction test, or native Tableau PDF was obtained.

Therefore this workbook remains a draft pending manual visual verification.
`reports/FPT_dashboard_portable.pdf` is a verified Python-rendered companion;
it is not a Tableau export. No `reports/FPT_dashboard.pdf` is supplied.

## Finish native verification and export

1. Open `FPT_revenue.twbx` in a compatible Tableau installation. If automatic
   file opening fails, use File → Open and navigate to the file directly.
2. If asked to locate the data, reconnect to `tableau/Data/dashboard_data.csv`.
   Its columns are `Period`, `Year`, `Metric`, and `Value`; it is already a long
   visualization table. Do not substitute the wider `quarterly.csv` file.
3. Inspect every worksheet and the dashboard. Check that all marks appear, the
   three forecast series have distinct labels, and units match the table above.
4. Select one Year in the revenue filter, verify only the revenue view changes,
   then reset to All. Verify Q3/Q4 actual values are 1,917 and 3,717 VND billion.
5. Use Tableau's Print/Print to PDF facility with the dashboard selected and a
   landscape page; save the genuine native output as
   `reports/FPT_dashboard.pdf`. Inspect the PDF for clipping before sharing it.

Native export is a separate Desktop/Server operation, not part of the Python
pipeline. Rebuilding the project deliberately leaves any genuine native export
untouched. The installed application displayed a Free Edition sharing notice;
no Tableau publishing, license activation, or purchase was attempted.
