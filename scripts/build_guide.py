"""Generate the complete project guide from the current validated analysis outputs."""
from pathlib import Path
from xml.sax.saxutils import escape
import json
import os
from tableau_status import native_export_status
from guide_interview import append_interview

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                               PageBreak, Image, Preformatted)

ROOT = Path(__file__).resolve().parents[1]
INK = colors.HexColor('#173347')
TEAL = colors.HexColor('#087F83')
PALE = colors.HexColor('#EAF4F4')
MUTED = colors.HexColor('#4F606D')
PAGE_W, PAGE_H = A4
WIDTH = PAGE_W - 104


def build():
    path = ROOT / 'reports/analysis.json'
    if not path.exists():
        raise FileNotFoundError('Run scripts/analyze.py before building the guide')
    results = json.loads(path.read_text())
    native_status = native_export_status(ROOT)
    h, m, qa = results['headline'], results['metrics'], results['qa']
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name='GuideTitle', fontName='Helvetica-Bold', fontSize=29, leading=35, textColor=INK, spaceAfter=20))
    styles.add(ParagraphStyle(name='GuideH1', fontName='Helvetica-Bold', fontSize=20, leading=25, textColor=INK, spaceAfter=16))
    styles.add(ParagraphStyle(name='GuideH2', fontName='Helvetica-Bold', fontSize=12, leading=16, textColor=TEAL, spaceBefore=13, spaceAfter=7))
    styles.add(ParagraphStyle(name='GuideBody', fontName='Helvetica', fontSize=10.3, leading=15.1, textColor=INK, spaceAfter=9))
    styles.add(ParagraphStyle(name='GuideSmall', fontName='Helvetica', fontSize=8.6, leading=12.5, textColor=MUTED, spaceAfter=7))
    styles.add(ParagraphStyle(name='GuideCell', fontName='Helvetica', fontSize=9, leading=12.7, textColor=INK))
    styles.add(ParagraphStyle(name='GuideCode', fontName='Courier', fontSize=8.8, leading=13.3, textColor=INK, backColor=PALE, borderPadding=10, spaceAfter=12))
    story = []

    def p(text, style='GuideBody'):
        story.append(Paragraph(text, styles[style]))

    def title(number, text):
        if story:
            story.append(PageBreak())
        p(f'FPT REVENUE PROJECT / {number:02d}', 'GuideSmall')
        p(text, 'GuideH1')

    def step(number, text):
        p(f'<b>{number}.</b> {text}')

    def table(headers, rows, widths):
        content = [[Paragraph(escape(str(x)), styles['GuideCell']) for x in headers]]
        content += [[Paragraph(str(x), styles['GuideCell']) for x in row] for row in rows]
        t = Table(content, colWidths=[WIDTH*x for x in widths], hAlign='LEFT', repeatRows=1)
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),PALE),('VALIGN',(0,0),(-1,-1),'TOP'),
                               ('LINEBELOW',(0,0),(-1,0),.8,TEAL),('LINEBELOW',(0,1),(-1,-1),.35,colors.HexColor('#DAE2E7')),
                               ('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),
                               ('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),8)]))
        story.append(t)
        story.append(Spacer(1,10))

    def code(text):
        story.append(Preformatted(text, styles['GuideCode']))

    def source(label, url):
        p(f'<link href="{escape(url)}" color="#087F83">{escape(label)}</link>', 'GuideSmall')

    p('A REPRODUCIBLE BUSINESS ANALYSIS', 'GuideSmall')
    story.append(Spacer(1,35))
    p('FPT Domestic IT<br/>Revenue, profitability<br/>and recovery', 'GuideTitle')
    p('Detailed implementation guide', 'GuideH2')
    p('Investigate the H1 2025 revenue dip, assess the quality of the recovery, and test what could have been anticipated with information available on 17 July 2025.')
    story.append(Spacer(1,20))
    table(['Primary investigation','Connected forecast case'],[
        ['Diagnose the size, timing and financial consequences of the dip. Identify the additional records needed to distinguish demand weakness from delivery timing.',
         'Compare a seasonal benchmark with a small growth-adjustment model, select its strength using earlier periods, and evaluate Q3-Q4 2025.']],[.5,.5])
    p('Historical scope covers 2023-2025. All monetary values use VND billion unless a chart explicitly states otherwise. The project focuses on FPT Corporation\'s Domestic IT Services segment.')
    p('The source snapshot, processing code, executed notebook, dashboard package and computed findings are included in the public repository. This guide explains the decisions and how to reproduce them.')
    source('Open the public project repository', 'https://github.com/quanhhg/fpt_rev')
    p('Guide generated directly from the validated analysis outputs. Financial findings are historical and source-vintage dependent.', 'GuideSmall')

    title(2, 'The problem and the decisions')
    p('After the H1 revenue dip, management needed to decide which delivery, demand and profitability issues warranted immediate investigation. The subsequent rebound makes it possible to evaluate the quality of that decision with hindsight.')
    table(['Question','Decision it supports'],[
        ['How much did revenue decline, and in which quarter?', 'Prioritize the period and business activity that deserve investigation.'],
        ['Was the decline material to group growth?', 'Scale management attention to the segment\'s contribution.'],
        ['Did the recovery restore profitability?', 'Determine whether revenue growth alone resolves the financial concern.'],
        ['Which explanation fits the evidence?', 'Choose the next records to examine and the owner of the investigation.'],
        ['Could the July information set predict H2?', 'Decide how much confidence to place in a revenue-monitoring forecast.']],[.47,.53])
    p('Audience and scope', 'GuideH2')
    p('The main audience is an analyst or manager evaluating business performance. Around three quarters of the investigation addresses diagnosis and business implications. The remaining portion tests a narrow historical forecast.')
    p('Investor relevance is assessed through profitability. Customer effects and delivered output require customer-level and project-level records that the selected public disclosures do not supply. The guide identifies those records explicitly.')
    p('Every answer should identify its metric, comparison period, reporting basis and evidential limit. A plausible explanation becomes a business hypothesis until the necessary records establish the mechanism.')

    title(3, 'Read the findings before the methods')
    table(['Computed measure','Result'],[
        ['H1 2025 domestic revenue',f'{h["h1_2025_revenue"]:,.0f} VND billion'],
        ['H1 change against 2024',f'{h["h1_change_vnd_bn"]:+,.0f} VND billion / {h["h1_yoy_pct"]:+.2f}%'],
        ['Q1 and Q2 contributions to the H1 change',f'{h["q1_change_vnd_bn"]:+,.0f} and {h["q2_change_vnd_bn"]:+,.0f} VND billion'],
        ['Q2 change against the same quarter of 2023',f'{h["q2_two_year_change_pct"]:+.2f}%'],
        ['Contribution to group H1 growth',f'{h["group_growth_contribution_pp"]:+.3f} percentage points'],
        ['H2 revenue growth',f'{h["h2_yoy_pct"]:.2f}%'],
        ['Q4 share of the H2 revenue increase',f'{h["q4_share_h2_increase_pct"]:.1f}%'],
        ['FY domestic PBT margin, original releases',f'{h["fy_2024_margin_pct"]:.2f}% in 2024; {h["fy_2025_margin_pct"]:.2f}% in 2025']],[.66,.34])
    p('The first two quarters should be considered separately. Their opposing contributions can make the half-year result appear milder than the quarter that generated the weakness. The H2 contribution split then shows how concentrated the rebound was.')
    p(f'The annual-report sensitivity uses FY2025 domestic PBT of {h["annual_report_2025_pbt"]:,.0f} VND billion, giving a margin of {h["annual_report_2025_margin_pct"]:.2f}%. The original management-release series and the later revision remain identifiable.')
    p('Use reports/findings.md for the full generated answers and reports/analysis.json for the machine-readable values behind this page.', 'GuideSmall')

    title(4, 'Follow the project flow')
    table(['Stage','Input and operation','Output'],[
        ['1. Source facts','Record cumulative financial values, release dates, source URLs and extraction method.','data/raw/disclosures.csv'],
        ['2. Clean and reconcile','Validate keys and units. Subtract the immediately preceding cumulative quarter.','quarterly_provenance.csv and quarterly.csv'],
        ['3. Explore and diagnose','Compare annual changes, contributions, margins and recovery concentration.','eda_summary.csv, figures, findings.md'],
        ['4. Reconstruct the July view','Filter facts by when all required sources became available.','Historical training series'],
        ['5. Select and score','Evaluate a fixed model grid on earlier origins, then score H2 once.','forecast_validation.csv and forecasts.csv'],
        ['6. Communicate','Read the same outputs into the notebook, Tableau workbook and guide.','Portable analytical deliverables']],[.2,.48,.32])
    p('The default workflow reproduces a fixed historical snapshot. A future update requires confirming new source facts and definitions before extending the case. Keeping the snapshot with the code allows an interviewer to reproduce the exact analysis.')
    p('The GitHub workflow runs the build on pushes and manual dispatch. Generated artifacts are attached to the workflow run. Native Tableau rendering is an application step and should be verified separately when the workbook is regenerated.')

    title(5, 'Set up and run the project')
    step(1, 'Download or clone the public repository, then open a terminal in the fpt_rev folder.')
    code('git clone https://github.com/quanhhg/fpt_rev.git\ncd fpt_rev')
    step(2, 'Create an isolated Python environment and install the declared dependencies. Python 3.12 or later is supported.')
    code('python3 -m venv .venv\nsource .venv/bin/activate\npython -m pip install -r requirements.txt')
    p('On Windows, activate with <font name="Courier">.venv\\Scripts\\activate</font>. The requirements file installs the numerical, charting, notebook and PDF libraries.')
    step(3, 'Run the complete workflow. Validation failures stop the build so incorrect inputs cannot silently propagate.')
    code('python run.py')
    step(4, 'Open reports/findings.md, notebooks/FPT_analysis.ipynb, tableau/FPT_revenue.twbx and this guide. Compare their headline values.')
    p('If a restricted environment cannot start a Jupyter kernel, use <font name="Courier">python run.py --skip-notebook</font>. The charts and other deliverables still rebuild. Execute the notebook later in an environment that permits local kernel communication.')
    p('Expected end state', 'GuideH2')
    p('The build produces clean data, source lineage, question answers, forecast scores, charts, a Tableau package and the guide. scripts/checks.py verifies key reporting-gap and forecast-leakage regressions during the normal run.')

    title(6, 'Collect and audit source data')
    step(1, 'Use FPT earnings announcements and reports to collect original cumulative Q1, H1, 9M and FY figures. Identify whether each amount is a management-release value or a later audited revision.')
    step(2, 'Store each fact as one row keyed by year, cumulative quarter and metric. Put monetary amounts in value_vnd_bn. Record source_id, source_url, published_on and method.')
    step(3, 'Confirm the publication date on the disclosure. A period ending on 30 June does not imply the figure was public on that date. Derived quarters become available only after every required source was published.')
    step(4, 'Check that duplicate keys represent an explicit reporting revision. Resolve the intended version before running the pipeline. Preserve later versions in documented sensitivity checks.')
    table(['Field or concept','How to interpret it'],[
        ['quarter = 2 in raw data','Cumulative H1, covering January-June.'],
        ['quarter = 2 in processed data','Standalone Q2, covering April-June.'],
        ['value_vnd_bn','A numeric amount in VND billion. Missing facts are omitted.'],
        ['published_on','The date associated with the source used for the fact.'],
        ['method','How the value was obtained, including any explicit derivation.']],[.4,.6])
    p('Use the source register and docs/sources.md for the exact collection method available in this build. Automated extraction still requires source-specific verification. Site layout changes can require adapter maintenance. A rebuilt output alone does not verify a changed source definition.')
    p('Do not sum Made-by-FPT, Domestic IT and group revenue. These are overlapping reporting levels. A product contribution bridge requires a consistent scope and reconciliation.')

    title(7, 'Clean, convert and reconcile')
    p('A cumulative release includes all earlier quarters in the year. To recover one quarter, subtract the immediately previous cumulative release. Both values must describe the same metric and reporting basis.')
    code('Q1 = reported Q1\nQ2 = reported H1 - reported Q1\nQ3 = reported 9M - reported H1\nQ4 = reported FY - reported 9M')
    step(1, 'Validate numeric values, quarter codes, unique keys, HTTPS source links and publication dates. A publication cannot precede the period it describes.')
    step(2, 'Shift the previous cumulative quarter key by one and join on year, quarter and metric. A missing adjacent report produces a missing quarter value.')
    step(3, 'Assign available_on as the later publication date of the current and previous cumulative inputs. Retain their source identifiers in quarterly_provenance.csv.')
    step(4, 'Check that four complete standalone quarters sum to the published FY total. Also reconcile Q1 plus Q2 to H1.')
    p('Why the keyed join matters', 'GuideH2')
    p('Subtracting the previous available row could turn a nine-month total minus Q1 into a false Q3 observation when H1 is missing. Matching the exact adjacent quarter prevents that error. A missing value remains visible through coverage counts.')
    p(f'This build contains {qa["raw_rows"]} cumulative fact rows and {qa["quarterly_rows"]} quarterly rows. {qa["fully_reconciled_series_years"]} complete metric-years reconcile to their FY controls. The missing-quarter count is {qa["missing_quarterly_facts"]}; missing adjacent cumulative inputs account for {qa["missing_adjacent_input_facts"]} of those values.', 'GuideSmall')

    title(8, 'Explore the pattern with EDA')
    step(1, 'Read eda_summary.csv to inspect each metric\'s count, range and missing-quarter count. Check surprising values against the source before interpreting them.')
    step(2, 'Compare each quarter with the same quarter a year earlier. Then inspect the within-year progression to see whether Q4 routinely differs from earlier quarters.')
    step(3, 'Plot revenue beside PBT margin. Revenue growth and financial recovery can differ when delivery mix, costs or investment change.')
    step(4, 'Compare the Q3 and Q4 contributions to the H2 rebound. Concentration in one quarter determines which project records would be most informative.')
    data_path = ROOT/'data/processed/quarterly.csv'
    if data_path.exists():
        os.environ.setdefault('MPLCONFIGDIR', str(ROOT/'work/matplotlib'))
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        import pandas as pd
        data = pd.read_csv(data_path)
        fig, ax = plt.subplots(figsize=(7,4), layout='constrained')
        for year, group in data.groupby('year'):
            ax.plot(group.quarter, group.domestic_revenue, marker='o', label=str(year))
        ax.set(title='Domestic IT revenue by calendar quarter', xlabel='Quarter',
               ylabel='VND billion', xticks=[1,2,3,4])
        ax.spines[['top','right']].set_visible(False)
        ax.legend(title='Year',frameon=False)
        ax.grid(axis='y',alpha=.18)
        image_path=ROOT/'work/guide_revenue.png'
        image_path.parent.mkdir(parents=True,exist_ok=True)
        fig.savefig(image_path,dpi=180)
        plt.close(fig)
        story.append(Image(str(image_path), width=WIDTH, height=WIDTH*4/7))
    p('This chart uses the same quarterly.csv as the complete EDA figure and Tableau workbook. Three annual cycles provide limited evidence about stable seasonality. Interpret repeated shapes descriptively and verify explanations against operational records.', 'GuideSmall')

    title(9, 'Measure contributions and profitability')
    p('Define R as segment revenue, P as segment profit before tax, and m as P divided by R. Subscripts 0 and 1 indicate the earlier and later comparison periods. Percentages use the same period in numerator and denominator.')
    code('Revenue change = R1 - R0\nYear-over-year growth (%) = 100 * (R1 / R0 - 1)\nPBT margin (%) = 100 * P / R\nGroup growth contribution (pp) =\n    100 * (segment R1 - segment R0) / group R0')
    p('The profit bridge divides the observed PBT change between revenue and margin changes. Using average endpoint values makes the split symmetric and ensures the two effects sum exactly to the total change.')
    code('Revenue effect = (R1 - R0) * (m1 + m0) / 2\nMargin effect = (m1 - m0) * (R1 + R0) / 2\nRevenue effect + margin effect = P1 - P0')
    table(['H1 profit bridge','VND billion'],[
        ['Revenue effect',f'{h["pbt_revenue_effect"]:+.2f}'],
        ['Margin effect',f'{h["pbt_margin_effect"]:+.2f}'],
        ['Total PBT change',f'{h["h1_pbt_change"]:+.2f}']],[.72,.28])
    p('These are arithmetic effects. A margin effect can include pricing, product mix, cost efficiency or investment. Investigating those mechanisms requires more detailed cost and contract data.')

    title(10, 'Challenge the explanations')
    table(['Explanation','Evidence and next test'],[
        ['Strong comparison base','A 23 July analyst report attributes the Q2 dip to large ERP and digitalization projects in Q2 2024. Compare acceptance dates and contract values. Its publication follows the forecast cutoff.'],
        ['Uneven offerings','Made-by-FPT grew while domestic revenue declined. Obtain reconciled product and service codes before quantifying offsets.'],
        ['Weaker demand','Domestic customer churn and complete bookings are unavailable in this dataset. Examine lost deals, cancellations, conversion and renewal cohorts.'],
        ['Profit pressure from investment','Later management commentary attributes some FY pressure to core platforms and AI infrastructure. Reconcile investment costs with project profitability.']],[.31,.69])
    p('Reporting-vintage sensitivity', 'GuideH2')
    p('The original January release reports FY2025 domestic PBT of 416 billion VND. The later annual report reports 440 billion VND. This project retains the original-release series and shows the annual-report value as a sensitivity. The source difference must remain visible when comparing margins.')
    p('Evidence standard', 'GuideH2')
    p('A number can establish the size of a change. A named analyst or management explanation records an attribution. A causal claim needs evidence that rules out plausible alternatives. Keep the action proportional to that distinction.')
    p('The source links, timing and follow-up records are collected in docs/driver_evidence.md. Their inclusion in retrospective interpretation does not make them eligible for the July forecast.')

    title(11, 'Build the historical forecast')
    p('The benchmark assumes a target quarter repeats the matching quarter one year earlier. It preserves a quarterly pattern with very few parameters. The candidate adjusts that value using recent annual growth, with shrinkage controlling how strongly the adjustment is applied.')
    p('Let y be quarterly revenue, g the median of up to four recent year-over-year growth rates, and alpha the adjustment strength. An alpha of zero reproduces the benchmark. An alpha of one applies the full recent growth signal.')
    code('Seasonal baseline for target quarter t = y[t - 4]\ng = median of up to four recent (y[t] / y[t-4] - 1)\nAdjusted forecast[t] = y[t - 4] * (1 + alpha * g)\nCandidate alpha values = 0, 0.25, 0.50, 0.75, 1')
    step(1, 'Filter training facts using available_on on or before 17 July 2025. Require a complete quarterly revenue sequence through 2025 Q2.')
    step(2, 'At each eligible earlier origin, require at least six training quarters and two subsequent target quarters whose results were available by July 2025.')
    step(3, 'Calculate each candidate\'s average absolute error across earlier two-quarter forecasts. Choose the smallest error, breaking ties toward the smaller alpha.')
    step(4, 'Use that alpha with the final July training set and forecast Q3 and Q4. Score those two outcomes once. Keep the benchmark and full-adjustment results visible.')
    p('The median reduces sensitivity to one extreme growth observation. Shrinkage limits extrapolation from a short history. The project was designed after the recovery was known, so describe it as a retrospective simulation.')

    title(12, 'Evaluate the forecast honestly')
    p('Absolute error measures the size of a miss in VND billion. MAE averages that amount across the targets. WAPE scales the total absolute miss by total actual revenue. Bias indicates whether forecasts tend to exceed actual revenue.')
    code('Error = forecast - actual\nMAE = mean(abs(error))\nWAPE (%) = 100 * sum(abs(error)) / sum(abs(actual))\nBias = mean(error)')
    table(['Model','MAE, VND bn','WAPE','Bias, VND bn'],[
        ['Seasonal baseline',f'{m["baseline"]["mae_vnd_bn"]:.1f}',f'{m["baseline"]["wape_pct"]:.1f}%',f'{m["baseline"]["bias_vnd_bn"]:+.1f}'],
        ['Full growth adjustment',f'{m["unshrunk_growth"]["mae_vnd_bn"]:.1f}',f'{m["unshrunk_growth"]["wape_pct"]:.1f}%',f'{m["unshrunk_growth"]["bias_vnd_bn"]:+.1f}'],
        ['Validation-selected',f'{m["selected"]["mae_vnd_bn"]:.1f}',f'{m["selected"]["wape_pct"]:.1f}%',f'{m["selected"]["bias_vnd_bn"]:+.1f}']],[.37,.23,.17,.23])
    p(f'The July training series contains {m["training_quarters"]} quarters. Earlier validation uses {m["cv_origins"]} origins and selects alpha = {m["selected_alpha"]:.2f}. Adjacent origins may share target quarters, so their errors are dependent.')
    table(['Target','Actual','Baseline','Selected'],[
        [r['period'],f'{r["actual"]:,.1f}',f'{r["baseline_forecast"]:,.1f}',f'{r["selected_forecast"]:,.1f}'] for r in results['forecasts']],[.25,.25,.25,.25])
    improvement = 100 * (m['baseline']['mae_vnd_bn'] - m['selected']['mae_vnd_bn']) / m['baseline']['mae_vnd_bn']
    p(f'The validation-selected forecast changes H2 MAE by {improvement:+.2f}% relative to the baseline, with a positive value indicating lower error. Consider the absolute difference alongside the percentage before judging its business value.')
    p('Two H2 outcomes provide a case-specific result. A correct recovery call alone cannot distinguish repeatable skill from luck. More comparable history and repeated future tests would support a stronger claim. The small sample does not justify calibrated prediction intervals.')

    title(13, 'Optimize without overfitting')
    p('For this dataset, runtime is already small. Optimization should preserve traceability and control model flexibility. The implemented choices make the pipeline straightforward to inspect and inexpensive to rebuild.')
    table(['Implementation choice','Benefit and cost'],[
        ['Sort and use keyed joins','Sorting grows approximately with n log n. Joining the immediately preceding quarter avoids repeated searches and prevents gap-related mistakes.'],
        ['Vectorized metric calculation','Pandas and NumPy apply differences, ratios and comparisons across whole columns. Keep one canonical output so the dashboard and guide use identical results.'],
        ['Fixed five-value alpha grid','Each earlier origin evaluates five simple candidates. The search is small, interpretable and reproducible.'],
        ['Median of recent growth','The median is less sensitive to one extreme growth rate. It can still lag a sudden structural change.'],
        ['Earlier validation only','The H2 test outcome cannot tune alpha. A regression check changes future actuals and verifies forecasts stay identical.'],
        ['Offline snapshot rebuild','Network availability cannot change the result during a normal build. Source refresh remains an explicit, auditable operation.']],[.36,.64])
    p('With F validation origins, K = 5 candidates and H = 2 forecast targets, a conservative candidate-evaluation bound is O(F x K x n log n), including defensive history sorting. That is negligible for a dozen quarters. Complicated caching or parallel model search would add maintenance work with little practical benefit.')
    p('When the dataset expands, profile the real run before optimizing further. Keep financial results and forecast comparisons identical when replacing an implementation.')

    title(14, 'Use Tableau and print the dashboard')
    step(1, 'Run the pipeline, then open tableau/FPT_revenue.twbx in Tableau Desktop. The package includes its CSV. Use Window > FPT revenue investigation, or click its dashboard tab. The delivered workbook was opened and printed in Tableau Desktop 2026.2 on 10 December 2026.')
    step(2, 'If Tableau requests a source location, reconnect to tableau/Data/dashboard_data.csv. This long-format file has Period and Metric as text dimensions, Year as an integer dimension, and Value as a numeric measure. Period contains labels such as 2025 Q2; it is not a date field.')
    step(3, 'Read Quarterly revenue and Year over year growth together, then inspect Profitability and Historical forecast. The Year selector affects revenue only. Open it and check or uncheck years; the other panels retain full context. Excluding 2025 leaves eight revenue marks totaling 15,318 VND billion. Reset All before printing.')
    step(4, 'Hover over a revenue mark and compare its Value with domestic_revenue in data/processed/quarterly.csv for the same Period. Monetary metrics use VND billion; growth and margin metrics use percent. Check that actuals and forecasts appear at 2025 Q3 and 2025 Q4, then return Year to all values before printing.')
    step(5, 'On macOS, select File > Print, then Active sheet in the Tableau print options. Choose PDF > Save as PDF. Set the destination to the repository reports folder and the filename to FPT_dashboard.pdf. The delivered export is one landscape A4 page.')
    step(6, 'Inspect the saved PDF for complete titles, axes, legends, units and chart edges. Baseline means the same-quarter-last-year forecast; Selected means the validation-selected growth adjustment. Their lines nearly overlap because the estimates differ by only about 5-8 VND billion; see the table on page 12.')
    p('Refreshing the data', 'GuideH2')
    p('The Python workflow rebuilds the data and workbook. Native printing is a separate Tableau Desktop step. reports/tableau_validation.json records the verified workbook, data, PDF and preview hashes; the build manifest flags changed inputs. Update that record only after repeating native checks, not merely to suppress a mismatch.')
    p(('Current delivery: the native Tableau PDF matches the verified workbook and data. The four rendered charts, full legend and source notes were visually inspected. ' if native_status['current'] else 'Current delivery: native export needs re-verification because the workbook, data or export has changed. ') + 'The Python-rendered FPT_dashboard_portable.pdf remains a separate companion. See tableau/README.md for verification details.', 'GuideSmall')

    title(15, 'Turn results into action and maintain the case')
    table(['Finding or uncertainty','Next action','Evidence that changes the decision'],[
        ['Q2 accounts for the H1 weakness','Review Q2 project acceptance milestones and prior-year large contracts with delivery and finance teams.','Confirmed delayed acceptance supports a timing explanation. Cancellations or shrinking signed orders support a demand review.'],
        ['Revenue and margin recovery differ','Review project gross margins, mix and investment costs with finance and business-unit leaders.','A cost reconciliation identifies whether pressure is planned investment, pricing or execution.'],
        ['Forecast evidence is limited','Track a simple seasonal benchmark and record each future forecast before the outcome arrives.','Repeated gains across independent periods would justify a more elaborate model.']],[.29,.36,.35])
    p('Maintenance sequence', 'GuideH2')
    p('Add newly verified facts with source and publication dates. Review changed reporting definitions and revisions. Run the workflow and regression checks. Compare the updated findings, notebook and dashboard. Inspect every revised PDF page. Commit only the intended source, code and generated deliverables.')
    p('Sources and further reading', 'GuideH2')
    source('FPT investor relations and earnings reports','https://fpt.com/en/ir')
    source('FPT H1 2025 disclosure','https://fpt.com/en/news/fpt-recorded-profit-before-tax-of-vnd-6-166-billion-representing-year-on-year-growth-of-18-5')
    source('FPT FY2025 original release','https://fpt.com/en/news/fpts-profit-before-tax-of-vnd-13039-billion-representing-yoy-growth-of-178')
    source('FPT annual report, domestic IT','https://bctn2025.fpt.com/en/business-performance-analysis/technology-sector/it-services-for-domestic-market/')
    source('VNDIRECT July 2025 earnings report','https://www.vndirect.com.vn/FPT_Earnings_20250723.pdf')
    source('Forecasting: Principles and Practice, baselines and time-series evaluation','https://otexts.com/fpp3/toolbox.html')
    p('The raw source register supplies the row-level financial provenance. The generated findings and source-vintage discussion remain the authoritative companion to this guide.', 'GuideSmall')

    title(16, 'Audit refreshed sources and revisions')
    p('The frozen snapshot contains manually audited public facts. The rebuild automates cleaning, analysis, charts, question calculations and exports. The source checker adds a bounded refresh audit that reports uncertain extraction for review.')
    step(1, 'Run the offline structural audit. It verifies unique fact keys and agreement between each fact and its registered source URL and availability date.')
    code('python scripts/check_sources.py')
    step(2, 'Fetch the registered sources when network access is available. To check one announcement first, select its source identifier.')
    code('python scripts/check_sources.py --online\npython scripts/check_sources.py --online --source-id FPT2025H1')
    step(3, 'Read reports/source_refresh.json and reports/source_candidates.csv. A matched anchor associates the candidate number with a relevant business and metric. Ambiguous values, blocked pages and changed wording require source inspection.')
    step(4, 'Resolve mismatches against the original labelled table before changing the curated fact. Record the reporting vintage, update its source metadata and rerun the offline build. The online audit exits with code 2 when selected facts remain unresolved.')
    p('Specific availability qualifications', 'GuideH2')
    p('The H1 2025 domestic PBT of 154 is directly reported in the issuer presentation. Its original publication day was not established, so the snapshot conservatively treats this fact as available on 10 December 2026, when it was verified. It contributes to retrospective profitability analysis. The revenue-only historical forecast uses the independently dated 17 July 2025 revenue release.')
    p('Q1 2025 domestic PBT of 24 uses a disclosed SSI table reproducing FPT figures. The source register identifies this secondary-source exception. The later annual-report revision and comparative product-ecosystem differences also remain documented in docs/sources.md.')
    p('The online audit uses at most four simultaneous downloads and records retrieval hashes. It checks registered documents. New periods, scanned tables, publication-date ambiguities and accounting changes require explicit source review before extending the historical case.', 'GuideSmall')

    title(17, 'The verified Tableau dashboard')
    p('This preview is rendered from the PDF exported through Tableau Desktop\'s native Print > PDF > Save as PDF workflow. The standalone landscape PDF is reports/FPT_dashboard.pdf; the image below is reduced to fit this guide.', 'GuideSmall')
    preview = ROOT/'reports/figures/tableau_native_preview.png'
    if preview.exists():
        story.append(Image(str(preview), width=WIDTH, height=WIDTH*1190/1684))
        story.append(Spacer(1,12))
    p('Reading the dashboard', 'GuideH2')
    p('Start with the revenue and growth panels to locate the Q2 weakness. Compare the profit-margin panel to assess recovery quality. The forecast panel shows how both estimates missed the year-end rebound. The footer keeps the original-release PBT basis and the short forecast evaluation visible.')
    table(['Native check','Observed result'],[
        ['Revenue, all years','12 marks; sum 24,411 VND billion.'],
        ['Revenue, excluding 2025','8 marks; sum 15,318 VND billion. Reset to All before export.'],
        ['Growth / margin / forecast','8 / 12 / 6 marks. Revenue filtering does not change their context.'],
        ['PDF inspection','One landscape page; complete chart titles, full Actual / Baseline / Selected legend and source notes.']],[.4,.6])

    append_interview(results, p, title, table, code, step)

    out = ROOT/'reports/FPT_project_guide.pdf'
    out.parent.mkdir(parents=True,exist_ok=True)
    doc = SimpleDocTemplate(str(out), pagesize=A4, rightMargin=52,leftMargin=52,
                            topMargin=49,bottomMargin=48, title='FPT Domestic IT Revenue Project Guide',
                            author='fpt_rev project', subject='Reproducible diagnosis and historical forecasting')
    def footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor('#C9D9DE'))
        canvas.line(52,38,PAGE_W-52,38)
        canvas.setFont('Helvetica',8)
        canvas.setFillColor(MUTED)
        canvas.drawString(52,25,'FPT DOMESTIC IT  |  PROJECT GUIDE')
        canvas.drawRightString(PAGE_W-52,25,str(document.page))
        canvas.restoreState()
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    print(f'Guide saved to {out.relative_to(ROOT)}')


if __name__=='__main__':
    build()
