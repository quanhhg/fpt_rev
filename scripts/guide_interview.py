"""Append the project walkthrough and interview preparation to the PDF guide."""


def append_interview(results, p, title, table, code, step):
    h, m = results['headline'], results['metrics']
    improvement = 100 * (m['baseline']['mae_vnd_bn'] - m['selected']['mae_vnd_bn']) / m['baseline']['mae_vnd_bn']

    title(18, 'Walkthrough: tell the business story')
    p('Present this as a business investigation connecting the revenue dip, the quality of the recovery and the limits of forecasting from public disclosures. The central finding is that Domestic IT revenue recovered, but the recovery was concentrated in Q4 and did not restore the previous year\'s profit margin.')
    p('<b>The key challenge:</b> the project establishes where and when the weakness occurred more convincingly than it establishes the exact operational cause. State that boundary directly when defending it.')
    p('A 60-90-second opening', 'GuideH2')
    p('"My project investigates the H1 2025 revenue decline in FPT\'s Domestic IT Services segment. I wanted to understand how large the decline was, where it occurred, whether the subsequent recovery resolved the business concern, and how predictable that recovery was."')
    p(f'"The project reconstructs quarterly figures from public cumulative disclosures and preserves the sources and reporting dates. It found that H1 revenue fell by VND {abs(h["h1_change_vnd_bn"]):.0f} billion, or {abs(h["h1_yoy_pct"]):.2f}%, with Q2 accounting for the weakness. Revenue subsequently recovered, but Q4 contributed about {h["q4_share_h2_increase_pct"]:.0f}% of the H2 increase, while full-year pre-tax profit margin remained below 2024."')
    p(f'"A separate historical forecast used information available by July 17, 2025. The selected model improved average error by only about {improvement:.1f}% over a seasonal baseline, and both underestimated the rebound. The recommendation is to investigate project delivery timing and project profitability, while retaining a simple forecasting benchmark until stronger evidence supports a more complex model."')
    p('Scope and decision', 'GuideH2')
    p('The scope is FPT Corporation\'s Domestic IT Services segment. FPT\'s total revenue continued to grow during the period. The management question is whether delivery timing, demand weakness or profitability deserves investigation, and whether the later recovery reduces that concern.')
    table(['Timeline','What the project does'],[
        ['Retrospective diagnosis','Examines 2023-2025, including the subsequent recovery.'],
        ['Historical forecast','Freezes the information set at 17 July 2025 and evaluates Q3-Q4 2025 separately.']],[.33,.67])
    p('This is a historical case study. It is not a forecast made today about FPT\'s future. H1 means January-June; H2 means July-December; PBT means profit before tax.', 'GuideSmall')

    title(19, 'Walkthrough: defend the dataset')
    p(f'The project contains {results["qa"]["raw_rows"]} cumulative financial facts from 14 registered sources and a processed table covering {results["qa"]["quarterly_rows"]} quarters. These are aggregate disclosures, not customer transactions. The forecast uses {m["training_quarters"]} training quarters. Do not describe 58 financial facts as 58 independent forecasting observations.')
    p('Explain the grain before the cleaning', 'GuideH2')
    p('One raw row represents a year, cumulative reporting quarter and financial metric. Raw Q2 means six months, Q3 means nine months and Q4 means the full year. One processed row represents a standalone calendar quarter. All monetary amounts use VND billion.')
    p('The critical transformation', 'GuideH2')
    p('To recover Q2 revenue, subtract the first-quarter amount from the first-half amount. Both inputs must describe the same metric, reporting scope and year.')
    code('Standalone Q2 = reported H1 - reported Q1')
    table(['Year','H1 revenue','Q1 revenue','Derived Q2'],[
        ['2024','3,504','1,472','2,032'],
        ['2025','3,459','1,583','1,876']],[.18,.27,.27,.28])
    p('Q2 therefore changed by 1,876 - 2,032 = -156 VND billion, or -7.68% relative to Q2 2024. This example demonstrates that the observation meaning was understood before calculating a trend.')
    p('A technical defence you can explain', 'GuideH2')
    p('"Each cumulative figure is matched to the immediately preceding cumulative period within the same year and metric. If that adjacent input is missing, the quarter stays missing. Subtracting the last available observation could accidentally turn several months into one quarter."')
    p('The pipeline also retains source lineage, distinguishes unavailable values from zero, rejects duplicate fact keys, and reconciles derived quarters to published totals. A derived quarter becomes available only when both required inputs are available.')
    p('Be precise about provenance: the initial facts were manually audited in an AI-assisted workflow. Most come from issuer disclosures; the source notes identify secondary-source exceptions and uncertain availability dates. Do not claim that every original publication date was conclusively established.', 'GuideSmall')
    p('Evidence to show: data/raw/disclosures.csv; data/processed/quarterly_provenance.csv; docs/data_dictionary.md; docs/sources.md.', 'GuideSmall')

    title(20, 'Walkthrough: defend the findings')
    table(['Finding','Business meaning','Boundary'],[
        [f'H1 revenue: {h["h1_change_vnd_bn"]:+.0f}bn ({h["h1_yoy_pct"]:+.2f}%)','Locate a modest aggregate decline more precisely.','This is a segment decline, not a total-FPT decline.'],
        [f'Q1: +{h["q1_change_vnd_bn"]:.0f}bn; Q2: {h["q2_change_vnd_bn"]:.0f}bn','Focus the investigation on Q2.','No specific customer or contract is identified.'],
        [f'Q2: {h["q2_yoy_pct"]:.2f}% versus 2024; +{h["q2_two_year_change_pct"]:.2f}% versus 2023','The comparison period changes the interpretation.','A strong base does not establish the entire cause.'],
        [f'Made-by-FPT H1: +{h["made_h1_yoy_pct"]:.1f}%','Disclosed indicators did not all weaken together.','The indicator is not a complete product contribution bridge.'],
        [f'Q4: {h["q4_share_h2_increase_pct"]:.1f}% of the H2 increase','Recovery was concentrated at year-end.','Timing is consistent with several explanations; delayed contracts are unproven.'],
        [f'FY revenue: +{h["fy_yoy_pct"]:.1f}%; PBT margin: {h["fy_2024_margin_pct"]:.2f}% to {h["fy_2025_margin_pct"]:.2f}%','Revenue recovery did not restore the earlier margin.','The arithmetic does not isolate pricing, efficiency or investment costs.']],[.34,.31,.35])
    p('Three details that prevent overclaiming', 'GuideH2')
    step(1, f'{h["q4_share_h2_increase_pct"]:.1f}% means Q4\'s share of the H2 <b>year-over-year increase</b>, not Q4\'s share of H2 revenue.')
    step(2, f'The later FY2025 PBT revision produces a {h["annual_report_2025_margin_pct"]:.2f}% margin. The concern survives that sensitivity check, but substituting the later 2025 figure is not a full reconciliation of all reporting revisions.')
    step(3, 'Q2 PBT margin actually increased while Q2 revenue declined. Avoid saying profitability deteriorated uniformly throughout the year: the main margin finding is the full-year comparison.')
    p('When asked about scale, Domestic IT\'s H1 revenue change contributed about -0.153 percentage points to group revenue growth. This is an arithmetic contribution, not a causal estimate of group performance.', 'GuideSmall')
    p('Evidence to show: reports/findings.md; reports/analysis.json; data/processed/quarterly.csv.', 'GuideSmall')

    title(21, 'Walkthrough: explain why and what next')
    p('Use three evidence levels when speaking. A number establishes the size or timing of a change. An attributed explanation identifies who proposed a driver. A causal claim requires evidence that separates competing explanations.')
    table(['Evidence level','Example'],[
        ['Calculated observation','Q2 accounts for the H1 revenue decline.'],
        ['Attributed explanation','A July analyst report attributed weakness to large ERP and digitalisation projects in the prior-year comparison period.'],
        ['Hypothesis needing internal data','Project acceptance delays shifted revenue into later quarters.']],[.34,.66])
    p('Later management commentary connected profitability pressure to platform and AI infrastructure investment. The project records these explanations but does not estimate their causal contributions. The July analyst explanation and later annual-report commentary were not available at the 17 July forecast cutoff.')
    p('Make the recommendation testable', 'GuideH2')
    table(['Question','Additional evidence','Management decision'],[
        ['Were projects delayed?','Planned versus actual acceptance dates, milestone revenue and backlog ageing.','Improve delivery and acceptance management if delays are confirmed.'],
        ['Was demand weakening?','Signed orders, cancellations, lost deals, conversion and renewal rates.','Investigate sales performance or retention if deterioration is confirmed.'],
        ['Why was the margin lower?','Project gross margins, overruns, overhead and investment-cost allocation.','Separate project economics from planned investment spending.']],[.24,.39,.37])
    p('A concise recommendation', 'GuideH2')
    p('"Review the Q2 delivery and commercial pipeline evidence even though aggregate revenue recovered. Separately reconcile project profitability and investment costs. Use a seasonal forecast benchmark for monitoring until repeated evaluations justify an alternative."')
    p('These are proposed next actions. The project did not implement them at FPT or measure resulting savings. Investor relevance is limited to financial performance; stock-price effects, customer churn, service quality and completed project output were not measured.', 'GuideSmall')
    p('Evidence to show: docs/driver_evidence.md and its dated source links.', 'GuideSmall')

    title(22, 'Walkthrough: explain the forecast')
    p('The baseline asks: "What if next quarter\'s revenue equals the same quarter last year?" The alternative adjusts that value using recent year-over-year growth. It takes the median of up to four recent growth rates and applies a proportion of the signal.')
    code('Forecast = same-quarter-last-year revenue * (1 + alpha * g)\ng = median of up to four recent year-over-year growth rates\nalpha candidates = 0, 0.25, 0.50, 0.75, 1')
    p(f'Alpha controls the strength of the adjustment. The pipeline selects {m["selected_alpha"]:.2f} using earlier forecast origins, then evaluates H2 2025 separately. Half the recent median growth signal is therefore applied to the baseline.')
    table(['H2 test metric','Seasonal baseline','Selected model'],[
        ['MAE, VND billion',f'{m["baseline"]["mae_vnd_bn"]:.1f}',f'{m["selected"]["mae_vnd_bn"]:.1f}'],
        ['WAPE',f'{m["baseline"]["wape_pct"]:.2f}%',f'{m["selected"]["wape_pct"]:.2f}%']],[.4,.3,.3])
    p(f'The improvement in MAE is only {improvement:.2f}%. Both forecasts underestimated the rebound, particularly Q4. The small gain does not justify a strong claim of predictive skill.')
    p('Explain the metrics in words', 'GuideH2')
    p('MAE is the average absolute miss in VND billion. WAPE is total absolute error divided by total actual revenue, expressed as a percentage. Do not convert 17.19% WAPE into a claim of "82.81% forecasting accuracy".')
    p('Defend the evaluation design', 'GuideH2')
    p(f'There are {m["training_quarters"]} training quarters, {m["cv_origins"]} earlier validation origins and two held-out H2 outcomes. Adjacent origins can share target quarters, so their errors are not independent. Chronological evaluation respects the order in which information became available.')
    p('A regression check changes future outcomes and verifies that predictions and the selected alpha stay unchanged. This tests an important form of leakage. It does not remove the broader hindsight limitation: the project itself was designed after the recovery was known.')
    p('Interview interpretation: "The more elaborate method added little value in this case. I would retain the seasonal benchmark and investigate whether project-level information improves forecasts across repeated future evaluations."')
    p('Evidence to show: scripts/analyze.py; scripts/checks.py; data/processed/forecast_validation.csv; page 12 for the individual forecasts.', 'GuideSmall')

    title(23, 'Present the project in five minutes')
    table(['Time','Message','What to show'],[
        ['0:00-0:30','State the segment, historical period and management decision.','One sentence defining the scope.'],
        ['0:30-1:30','Explain the cumulative-to-quarterly conversion.','The Q2 worked example on page 19.'],
        ['1:30-3:00','Show the dip, Q4 concentration and full-year margin result.','Revenue, growth and profitability panels.'],
        ['3:00-4:00','Explain the forecast benchmark, chronological evaluation and small improvement.','Forecast panel and MAE comparison.'],
        ['4:00-5:00','Present the investigation priorities, limitations and next data request.','The decision table on page 21.']],[.20,.47,.33])
    p('Walk through Tableau in the same order', 'GuideH2')
    step(1, 'Revenue: locate the H1 dip and later rebound. Explain the distinction between a segment and the consolidated company.')
    step(2, 'Growth: compare matching quarters, identify Q2 weakness and make the comparison-base limitation explicit.')
    step(3, 'Profitability: distinguish revenue growth from restoration of the full-year PBT margin. Do not imply every quarter had weaker margins.')
    step(4, 'Forecast: explain why the two estimated lines nearly overlap and why neither captured the size of the rebound.')
    step(5, 'Demonstrate that the Year selector changes revenue only. Reset All so the next viewer sees the complete case.')
    p('Explain the implication of each chart before describing how it was constructed. Keep the original four charts central; open code or provenance only when a question calls for deeper evidence.')
    p('A useful answer pattern', 'GuideH2')
    p('<b>Claim:</b> what changed. <b>Evidence:</b> the calculation and source. <b>Boundary:</b> what that evidence cannot establish. <b>Action:</b> the decision or additional record that follows.')
    p('For a short interview slot, use the opening on page 18 and one finding with its recommendation. For a longer discussion, keep the Q2 calculation, source-vintage example and leakage test ready to demonstrate.', 'GuideSmall')

    title(24, 'Interview Q&amp;A: evidence and methods')
    p('1. Did you actually find the root cause?', 'GuideH2')
    p('"I located the weakness and assessed competing explanations. Public aggregates cannot establish the contract-level cause. I specified the internal evidence needed to distinguish project timing from demand weakness."')
    p('If challenged further, explain which observation would change your recommendation: delayed acceptance supports a delivery review; cancellations or deteriorating conversion support a demand review. A plausible explanation is not proof.')
    p('2. Is 12 quarters enough?', 'GuideH2')
    p('"It supports this descriptive case. The forecasting evidence is exploratory: only ten training quarters, three earlier validation origins and two test quarters. I would not claim that these results establish general predictive reliability."')
    p('The 58 raw facts include different metrics and cumulative periods. They do not increase the time-series sample to 58 independent quarterly revenue observations.')
    p('3. Why not use XGBoost or an LSTM?', 'GuideH2')
    p('"The available sample does not justify that model flexibility. I prioritised a transparent baseline and chronological evaluation. More parameters and a larger model search would increase the risk of selecting a pattern that does not generalise."')
    p('The important optimisation is controlling model flexibility. Keyed joins, vectorised calculations and a five-value parameter grid keep the pipeline simple and inexpensive. Do not claim a large speed improvement without a measured comparison.')
    p('4. The full-growth adjustment scored better on H2. Why not select it?', 'GuideH2')
    p('"Selection used earlier validation. Switching models after seeing H2 would use the test set for tuning. I report the full-growth result for transparency, but keep the pre-test selection rule intact."')
    p(f'The full-growth model\'s H2 MAE is {m["unshrunk_growth"]["mae_vnd_bn"]:.1f} billion VND, compared with {m["selected"]["mae_vnd_bn"]:.1f} for the validation-selected model. A better result on two test quarters does not retrospectively justify selecting it.', 'GuideSmall')

    title(25, 'Interview Q&amp;A: delivery and impact')
    p('5. Is everything automated?', 'GuideH2')
    p('"Downstream processing is reproducible. Initial fact verification and ambiguous source refreshes require review. Native Tableau PDF export is a separate application step. The build detects when changes make the saved native export stale."')
    p('Be ready to distinguish the offline snapshot rebuild, the online source audit, and the native Tableau print operation. An HTTP response or a number appearing on a page does not establish a correctly extracted financial fact.')
    p('6. What happened to investors and customers?', 'GuideH2')
    p('"I assessed shareholder-relevant profitability. I did not measure stock-price effects, customer churn, service quality or completed project output. Those questions need additional datasets and, for causal market effects, a separate research design."')
    p('Do not treat new contracts or bookings as delivered output, or use Global IT customer indicators to explain Domestic IT demand without reconciling scope.')
    p('7. What business impact did the project achieve?', 'GuideH2')
    p('"It produced a reproducible diagnosis and a prioritised investigation plan. Business impact would require implementation and subsequent measurement. I cannot claim that the project increased FPT revenue or reduced costs."')
    p('You can demonstrate delivered analytical capabilities: traceable quarterly figures, source-vintage handling, a leakage regression check, a working Tableau dashboard and an honest assessment of forecast performance.')
    p('8. How do you know the output is reliable?', 'GuideH2')
    p('"The pipeline checks missing adjacent periods, publication dates, reconciliation to H1 totals and forecast leakage. I can trace a dashboard value to its source. The Tableau package was opened in Desktop, its filter was tested, and its native PDF was rendered and visually inspected."')
    p('Describe these as checks performed in the project. Only claim you personally performed a check once you have reproduced it yourself. Source discrepancies, rounding and the small forecast sample remain limitations after the tests pass.', 'GuideSmall')

    title(26, 'Own the work and practise your defence')
    p('This project was built with substantial AI assistance. Present it as an AI-assisted project and explain your actual contribution. Do not claim that you independently coded and validated every component if that is not what happened.')
    p('If asked about AI assistance', 'GuideH2')
    p('"I used AI assistance for implementation and documentation. I can explain the business framing, data transformations, evaluation choices and limitations. I distinguish the checks performed in the project from the work I have personally reproduced."')
    p('Use that wording only when it accurately describes your current understanding. If you have not yet reproduced a component, say so and practise it before the interview.')
    p('Six things to do yourself before presenting', 'GuideH2')
    step(1, 'Recalculate the Q2 decline from the source figures without relying on the dashboard.')
    step(2, 'Explain the grain of the raw cumulative facts and the processed quarterly table.')
    step(3, 'Trace one plotted value back through quarterly_provenance.csv to its source and availability date.')
    step(4, 'Explain the forecast formula, the role of alpha and why the test set cannot select the model.')
    step(5, 'Run the pipeline and explain one meaningful regression check, including what failure it prevents.')
    step(6, 'State one finding, its limitation and the management action it supports, without exaggerating causality or impact.')
    p('Rehearsal prompts', 'GuideH2')
    table(['Exercise','What a strong answer demonstrates'],[
        ['One-minute project explanation','A clear decision, two findings and an actionable conclusion.'],
        ['Two-minute technical drill','Correct quarterly reconstruction and source lineage.'],
        ['Challenge the result','Willingness to acknowledge weak forecast gains and unresolved causes.']],[.4,.6])
    p('Use the project files as evidence, not as a script to memorise. The goal is to explain why each decision was made, what the result supports, and what you would investigate next.', 'GuideSmall')
