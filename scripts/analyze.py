"""Rebuild traceable quarterly facts, diagnosis and a small historical forecast test."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CUTOFF = pd.Timestamp('2025-07-17')
METRICS = ['domestic_revenue', 'domestic_pbt', 'made_by_fpt_revenue',
           'group_revenue', 'global_revenue']


def load_raw(path):
    raw = pd.read_csv(path)
    required = {'year', 'quarter', 'metric', 'value_vnd_bn', 'source_id',
                'published_on', 'source_url', 'method'}
    if not required.issubset(raw.columns):
        raise ValueError(f'Missing columns: {required - set(raw.columns)}')
    keys = ['year', 'quarter', 'metric']
    if raw.duplicated(keys).any():
        raise ValueError('Duplicate cumulative fact keys require explicit source resolution')
    raw['value_vnd_bn'] = pd.to_numeric(raw.value_vnd_bn, errors='raise').astype(float)
    raw['published_on'] = pd.to_datetime(raw.published_on, errors='raise')
    if raw.published_on.isna().any():
        raise ValueError('Every fact requires a documented availability date')
    for field in ['source_id','source_url','method']:
        if raw[field].isna().any() or raw[field].astype(str).str.strip().eq('').any():
            raise ValueError(f'Every fact requires nonblank {field}')
    if raw.value_vnd_bn.isna().any() or not np.isfinite(raw.value_vnd_bn).all():
        raise ValueError('Raw facts must be finite; omit missing facts instead of entering zero')
    if not raw.quarter.isin([1, 2, 3, 4]).all():
        raise ValueError('Invalid cumulative quarter')
    if not raw.source_url.str.startswith('https://').all():
        raise ValueError('Every fact needs a source URL')
    raw['quarter_end'] = pd.PeriodIndex.from_fields(year=raw.year, quarter=raw.quarter,
                                       freq='Q').to_timestamp(how='end').normalize()
    if (raw.published_on < raw.quarter_end).any():
        raise ValueError('A publication predates its reported period end')
    return raw.sort_values(keys).reset_index(drop=True)


def quarterly_facts(raw):
    """Subtract only the immediately preceding cumulative quarter in the same year."""
    keys = ['year', 'quarter', 'metric']
    previous = raw[keys + ['value_vnd_bn', 'published_on', 'source_id']].copy()
    previous['quarter'] += 1
    joined = raw.merge(previous, on=keys, how='left', suffixes=('', '_previous'), validate='one_to_one')
    joined['value'] = joined.value_vnd_bn - joined.value_vnd_bn_previous
    first = joined.quarter.eq(1)
    joined.loc[first, 'value'] = joined.loc[first, 'value_vnd_bn']
    joined['available_on'] = joined[['published_on', 'published_on_previous']].max(axis=1)
    joined['calculation'] = np.where(first, 'Q1 as reported', 'Current YTD minus previous YTD')
    return joined


def forecast(history, targets, alpha):
    """Seasonal naive with a shrunk, median recent year-over-year growth adjustment."""
    history = history.sort_index()
    growth = history / history.shift(4) - 1
    recent = growth.dropna().tail(4)
    g = float(recent.median()) if len(recent) else 0.0
    predictions = []
    for target in targets:
        prior = target - 4
        if prior not in history.index:
            raise ValueError(f'Missing same quarter last year for {target}')
        predictions.append(float(history.loc[prior]) * (1 + alpha * g))
    return np.asarray(predictions), g


def score(actual, predicted):
    error = np.asarray(predicted) - np.asarray(actual)
    return {'mae_vnd_bn': float(np.abs(error).mean()),
            'wape_pct': float(100 * np.abs(error).sum() / np.abs(actual).sum()),
            'bias_vnd_bn': float(error.mean())}


def evaluate(raw, facts):
    domestic = facts[facts.metric.eq('domestic_revenue') & facts.value.notna()].copy()
    domestic['period'] = pd.PeriodIndex.from_fields(year=domestic.year, quarter=domestic.quarter, freq='Q')
    all_values = domestic.set_index('period').value.sort_index()
    available = domestic[domestic.available_on.le(CUTOFF)]
    history = available.set_index('period').value.sort_index()
    if not len(history) or history.index.max() != pd.Period('2025Q2'):
        raise ValueError('Forecast requires a contemporaneous series through 2025Q2')
    if len(history) != len(pd.period_range(history.index.min(),history.index.max(),freq='Q')):
        raise ValueError('Missing training quarters prevent a lag-four comparison')
    alphas = [0.0, 0.25, 0.5, 0.75, 1.0]
    folds = []
    # Each origin uses its own publication cutoff. Validation outcomes must also
    # have become available by the July decision date.
    for origin_row in available.sort_values('period').itertuples():
        train = domestic[domestic.available_on.le(origin_row.available_on)]
        train = train[train.period.le(origin_row.period)].set_index('period').value.sort_index()
        targets = pd.period_range(origin_row.period + 1, periods=2, freq='Q')
        if len(train) < 6 or not all(t in history.index for t in targets):
            continue
        if len(train.index) != len(pd.period_range(train.index.min(), train.index.max(), freq='Q')):
            continue
        for alpha in alphas:
            predicted, growth = forecast(train, targets, alpha)
            actual = history.loc[targets].to_numpy()
            for target, actual_value, pred in zip(targets, actual, predicted):
                folds.append({'origin': str(origin_row.period), 'available_on': str(origin_row.available_on.date()),
                              'target': str(target), 'alpha': alpha, 'actual': actual_value,
                              'prediction': pred, 'absolute_error': abs(pred-actual_value)})
    cv = pd.DataFrame(folds)
    selected = 0.0
    cv_scores = []
    if len(cv):
        cv_scores = cv.groupby('alpha').absolute_error.mean().reset_index(name='mae_vnd_bn').to_dict('records')
        selected = min(cv_scores, key=lambda row: (row['mae_vnd_bn'], row['alpha']))['alpha']
    targets = pd.period_range('2025Q3', periods=2, freq='Q')
    actual = all_values.loc[targets].to_numpy()
    baseline, growth = forecast(history, targets, 0)
    candidate, _ = forecast(history, targets, 1)
    chosen, _ = forecast(history, targets, selected)
    rows = [{'year': t.year, 'quarter': t.quarter, 'period': str(t), 'actual': float(a),
             'baseline_forecast': float(b), 'trend_forecast': float(c), 'selected_forecast': float(s)}
            for t, a, b, c, s in zip(targets, actual, baseline, candidate, chosen)]
    return {'cutoff': str(CUTOFF.date()), 'training_quarters': len(history),
            'selected_alpha': selected, 'recent_median_yoy': growth,
            'cv_origins': int(cv.origin.nunique()) if len(cv) else 0,
            'cv_scores': cv_scores, 'baseline': score(actual, baseline),
            'unshrunk_growth': score(actual, candidate), 'selected': score(actual, chosen),
            'forecasts': rows}, cv


def run():
    processed, reports = ROOT/'data/processed', ROOT/'reports'
    processed.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)
    raw = load_raw(ROOT/'data/raw/disclosures.csv')
    facts = quarterly_facts(raw)
    facts.to_csv(processed/'quarterly_provenance.csv', index=False, date_format='%Y-%m-%d')
    wide = facts.pivot(index=['year', 'quarter', 'quarter_end'], columns='metric', values='value').reset_index()
    for metric in METRICS:
        if metric not in wide:
            wide[metric] = np.nan
    wide = wide.sort_values(['year', 'quarter']).reset_index(drop=True)
    prior = wide[['year', 'quarter', 'domestic_revenue']].copy()
    prior['year'] += 1
    wide = wide.merge(prior, on=['year', 'quarter'], how='left', suffixes=('', '_prior'))
    wide['domestic_yoy_pct'] = 100 * (wide.domestic_revenue / wide.domestic_revenue_prior - 1)
    wide['domestic_margin_pct'] = 100 * wide.domestic_pbt / wide.domestic_revenue
    wide['period'] = wide.year.astype(str) + ' Q' + wide.quarter.astype(str)
    forecast_results, cv = evaluate(raw, facts)
    predictions = pd.DataFrame(forecast_results['forecasts'])
    wide = wide.merge(predictions.drop(columns=['actual','period']), on=['year','quarter'], how='left')
    wide.to_csv(processed/'quarterly.csv', index=False, date_format='%Y-%m-%d')
    predictions.to_csv(processed/'forecasts.csv', index=False)
    cv.to_csv(processed/'forecast_validation.csv', index=False)
    diagnostics = wide[METRICS].describe().T
    diagnostics['missing_quarters'] = wide[METRICS].isna().sum()
    diagnostics.to_csv(processed/'eda_summary.csv')
    cumulative = raw.pivot(index=['year','quarter'], columns='metric', values='value_vnd_bn')
    def value(year, quarter, metric):
        return float(cumulative.loc[(year,quarter), metric])
    h1_old, h1_new = value(2024,2,'domestic_revenue'), value(2025,2,'domestic_revenue')
    full_old, full_new = value(2024,4,'domestic_revenue'), value(2025,4,'domestic_revenue')
    p_old, p_new = value(2024,2,'domestic_pbt'), value(2025,2,'domestic_pbt')
    m_old, m_new = p_old/h1_old, p_new/h1_new
    headline = {'h1_2024_revenue':h1_old, 'h1_2025_revenue':h1_new,
                'h1_change_vnd_bn':h1_new-h1_old, 'h1_yoy_pct':100*(h1_new/h1_old-1),
                'fy_yoy_pct':100*(full_new/full_old-1),
                'h2_yoy_pct':100*((full_new-h1_new)/(full_old-h1_old)-1),
                'h1_2024_margin_pct':100*m_old, 'h1_2025_margin_pct':100*m_new,
                'h1_pbt_change':p_new-p_old,
                'pbt_revenue_effect':(h1_new-h1_old)*(m_old+m_new)/2,
                'pbt_margin_effect':(m_new-m_old)*(h1_old+h1_new)/2,
                'group_growth_contribution_pp':100*(h1_new-h1_old)/value(2024,2,'group_revenue')}
    q25 = wide[wide.year.eq(2025)].set_index('quarter')
    q24 = wide[wide.year.eq(2024)].set_index('quarter')
    headline['q1_change_vnd_bn'] = float(q25.loc[1,'domestic_revenue']-q24.loc[1,'domestic_revenue'])
    headline['q2_change_vnd_bn'] = float(q25.loc[2,'domestic_revenue']-q24.loc[2,'domestic_revenue'])
    headline['q2_yoy_pct'] = float(q25.loc[2,'domestic_yoy_pct'])
    q23 = wide[wide.year.eq(2023)].set_index('quarter')
    if 2 in q23.index and pd.notna(q23.loc[2,'domestic_revenue']):
        headline['q2_two_year_change_pct'] = float(100*(q25.loc[2,'domestic_revenue']/q23.loc[2,'domestic_revenue']-1))
    headline['q3_change_vnd_bn'] = float(q25.loc[3,'domestic_revenue']-q24.loc[3,'domestic_revenue'])
    headline['q4_change_vnd_bn'] = float(q25.loc[4,'domestic_revenue']-q24.loc[4,'domestic_revenue'])
    headline['q4_share_h2_increase_pct'] = 100*headline['q4_change_vnd_bn']/((full_new-h1_new)-(full_old-h1_old))
    headline['fy_2024_margin_pct'] = 100*value(2024,4,'domestic_pbt')/full_old
    headline['fy_2025_margin_pct'] = 100*value(2025,4,'domestic_pbt')/full_new
    # A separate later-vintage sensitivity, explicitly sourced in driver_evidence.md.
    headline['annual_report_2025_pbt'] = 440.0
    headline['annual_report_2025_margin_pct'] = 100*440.0/full_new
    made_old,made_new = value(2024,2,'made_by_fpt_revenue'),value(2025,2,'made_by_fpt_revenue')
    headline['made_h1_yoy_pct'] = 100*(made_new/made_old-1)
    questions = [
      {'question':'How large and concentrated was the dip?',
       'answer':f'H1 revenue changed by {h1_new-h1_old:+,.0f} billion VND ({headline["h1_yoy_pct"]:+.2f}%). Q1 contributed {headline["q1_change_vnd_bn"]:+,.0f} and Q2 {headline["q2_change_vnd_bn"]:+,.0f} billion VND.',
       'evidence':'Quarterly revenue reconciled to published H1 totals.',
       'limitation':'Rounded management disclosures can differ from audited or restated figures.'},
      {'question':'How much did Domestic IT weigh on group growth?',
       'answer':f'The domestic revenue change contributed {headline["group_growth_contribution_pp"]:+.3f} percentage points to H1 group revenue growth.',
       'evidence':'Domestic absolute change divided by prior-year group revenue.',
       'limitation':'This is an arithmetic contribution, not a causal estimate or total company decline.'},
      {'question':'Did all domestic offerings weaken?',
       'answer':f'Made-by-FPT H1 revenue grew {headline["made_h1_yoy_pct"]:.1f}% while total domestic revenue fell.',
       'evidence':'Published selected product-ecosystem indicator.',
       'limitation':'Comprehensive product/customer splits are unavailable. Do not subtract overlapping indicators without a scope reconciliation.'},
      {'question':'Did revenue recovery restore profitability?',
       'answer':f'Full-year revenue grew {headline["fy_yoy_pct"]:.1f}%. Reported Domestic IT PBT margin moved from {headline["fy_2024_margin_pct"]:.2f}% to {headline["fy_2025_margin_pct"]:.2f}%.',
       'evidence':'FY PBT divided by FY revenue on the selected management-report basis.',
       'limitation':f'The later annual report gives PBT of 440 billion VND and margin of {headline["annual_report_2025_margin_pct"]:.2f}%. Margin change alone does not isolate pricing, project mix, investment costs or delivery efficiency.'},
      {'question':'How concentrated was the H2 rebound?',
       'answer':f'H2 revenue grew {headline["h2_yoy_pct"]:.1f}%. Q3 added {headline["q3_change_vnd_bn"]:.0f} billion VND and Q4 added {headline["q4_change_vnd_bn"]:.0f} billion VND versus the same quarters of 2024. Q4 supplied {headline["q4_share_h2_increase_pct"]:.1f}% of the H2 increase.',
       'evidence':'Standalone Q3 and Q4 derived from the original cumulative releases.',
       'limitation':'A year-end concentration is consistent with project timing but cannot identify individual contracts.'},
      {'question':'Which explanations fit the available evidence?',
       'answer':'An external July 23 analyst report attributes the Q2 dip to large ERP and digitalization projects in the prior-year comparison period. Later FPT management commentary links FY profitability pressure to platform and AI infrastructure investment.',
       'evidence':'See docs/driver_evidence.md for source links, publication timing and competing explanations.',
       'limitation':'These attributions do not quantify causal contributions. Both are later than the July 17 forecast information cutoff.'},
      {'question':'Was the H2 recovery forecastable with the July information set?',
       'answer':f'The selected shrinkage factor was {forecast_results["selected_alpha"]:.2f}. H2 MAE was {forecast_results["selected"]["mae_vnd_bn"]:.1f} billion VND versus {forecast_results["baseline"]["mae_vnd_bn"]:.1f} for the seasonal baseline.',
       'evidence':f'{forecast_results["training_quarters"]} training quarters, {forecast_results["cv_origins"]} earlier validation origins, two H2 targets.',
       'limitation':'Retrospective exercise designed with the recovery already known. Two target quarters cannot establish general predictive skill.'},
      {'question':'What can be established about investors, customers and output?',
       'answer':'Profitability provides a shareholder-relevant financial measure. Public segment disclosures do not identify churn, customer outcomes or completed project output.',
       'evidence':'Coverage audit of the selected public disclosures.',
       'limitation':'Stock-market causal effects require a separate event study. New contracts are not completed delivery.'}
    ]
    if 'q2_two_year_change_pct' in headline:
        questions.insert(1, {'question':'Does the comparison period change the interpretation?',
          'answer':f'Q2 2025 revenue changed {headline["q2_yoy_pct"]:+.1f}% versus Q2 2024 and {headline["q2_two_year_change_pct"]:+.1f}% versus Q2 2023.',
          'evidence':'Matching-quarter comparison across the three years.',
          'limitation':'The two-year comparison provides scale context. It does not prove that a strong base caused the decline.'})
    reconciled = 0
    for (year, metric), part in facts.groupby(['year','metric']):
        if set(part.quarter)=={1,2,3,4} and part.value.notna().all():
            if not np.isclose(part.value.sum(),part.loc[part.quarter.eq(4),'value_vnd_bn'].iloc[0],atol=1e-8):
                raise ValueError(f'Failed FY reconciliation {year} {metric}')
            reconciled += 1
    if not np.isclose(headline['pbt_revenue_effect']+headline['pbt_margin_effect'],p_new-p_old):
        raise ValueError('Profit bridge failed')
    qa = {'raw_rows':len(raw), 'quarterly_rows':len(wide), 'fully_reconciled_series_years':reconciled,
          'missing_quarterly_facts':int(wide[METRICS].isna().sum().sum()),
          'missing_adjacent_input_facts':int(facts.value.isna().sum()), 'duplicate_keys':0,
          'forecast_cutoff':str(CUTOFF.date()), 'checks_passed':True}
    results = {'headline':headline, 'questions':questions, 'metrics':forecast_results,
               'forecasts':forecast_results['forecasts'], 'qa':qa}
    (reports/'analysis.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')
    text = ['# FPT revenue investigation','', 'All monetary amounts are VND billion. Historical case, 2023–2025.','']
    for question in questions:
        text += ['## '+question['question'],'',question['answer'],'',
                 'Evidence: '+question['evidence'],'','Limit: '+question['limitation'],'']
    text += ['## Recommended next actions','',
      'Review Q2 project milestones and acceptance dates alongside signed orders, cancellations and renewal rates. Compare government and enterprise customers only once their contract-level definitions are reconciled.', '',
      'Maintain targeted pipeline and delivery reviews even when aggregate revenue rebounds. The full-year margin result makes project profitability and investment-cost attribution a separate follow-up.', '',
      'Use the seasonal baseline for monitoring unless repeated future tests justify an alternative. Investigate forecast misses with project-level evidence. Historical errors do not establish a calibrated probability interval.', '',
      'Sources and calculation lineage are in data/raw/sources.csv and data/processed/quarterly_provenance.csv.']
    (reports/'findings.md').write_text('\n'.join(text)+'\n')
    readme_path=ROOT/'README.md'
    if readme_path.exists():
        readme=readme_path.read_text()
        start,end='<!-- RESULTS START -->','<!-- RESULTS END -->'
        improvement=100*(1-forecast_results['selected']['mae_vnd_bn']/forecast_results['baseline']['mae_vnd_bn'])
        summary=(f'{start}\n## Main findings\n\n'
          f'- H1 Domestic IT revenue declined **{h1_old-h1_new:,.0f} billion VND ({abs(headline["h1_yoy_pct"]):.2f}%)**. Q2 revenue fell **{abs(headline["q2_yoy_pct"]):.2f}%** year over year.\n'
          f'- Q4 accounted for **{headline["q4_share_h2_increase_pct"]:.1f}%** of the H2 revenue increase.\n'
          f'- FY revenue grew **{headline["fy_yoy_pct"]:.1f}%**, while original-release PBT margin moved from **{headline["fy_2024_margin_pct"]:.2f}% to {headline["fy_2025_margin_pct"]:.2f}%**. The annual-report revision gives **{headline["annual_report_2025_margin_pct"]:.2f}%**.\n'
          f'- The validation-selected forecast reduced H2 MAE by only **{improvement:.2f}%** versus the seasonal baseline. Both underestimated the rebound. Ten training quarters and two test quarters limit the conclusion.\n\n'
          f'{end}')
        if start in readme and end in readme:
            readme=readme[:readme.index(start)]+summary+readme[readme.index(end)+len(end):]
        else:
            readme=readme.replace('## Questions',summary+'\n\n## Questions',1)
        readme_path.write_text(readme)
    print(json.dumps({'headline':headline,'forecast':forecast_results,'qa':qa},indent=2))
    return results


if __name__=='__main__':
    run()
