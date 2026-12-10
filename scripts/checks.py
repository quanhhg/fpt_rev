"""Regression checks for reporting gaps and historical forecast leakage."""
import unittest
import pandas as pd
import numpy as np
from tempfile import TemporaryDirectory
from pathlib import Path
from analyze import load_raw, quarterly_facts, evaluate, ROOT


class FinancialPipelineChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=load_raw(ROOT/'data/raw/disclosures.csv')

    def test_missing_adjacent_quarter_stays_missing(self):
        subset=self.raw[~((self.raw.year==2024)&(self.raw.quarter==1))]
        facts=quarterly_facts(subset)
        self.assertTrue(facts.loc[(facts.year==2024)&(facts.quarter==2),'value'].isna().all())

    def test_future_outcomes_cannot_change_forecasts_or_selected_alpha(self):
        original,_=evaluate(self.raw,quarterly_facts(self.raw))
        modified=self.raw.copy()
        mask=(modified.year==2025)&modified.quarter.ge(3)&modified.metric.eq('domestic_revenue')
        modified.loc[mask,'value_vnd_bn'] *= 1.5
        changed,_=evaluate(modified,quarterly_facts(modified))
        self.assertEqual(original['selected_alpha'],changed['selected_alpha'])
        for left,right in zip(original['forecasts'],changed['forecasts']):
            self.assertEqual(left['selected_forecast'],right['selected_forecast'])
            self.assertEqual(left['baseline_forecast'],right['baseline_forecast'])

    def test_quarterly_revenues_reconcile_to_h1(self):
        facts=quarterly_facts(self.raw)
        for year in [2024,2025]:
            quarters=facts[(facts.year==year)&facts.metric.eq('domestic_revenue')&facts.quarter.le(2)]
            expected=self.raw.loc[(self.raw.year==year)&self.raw.quarter.eq(2)&self.raw.metric.eq('domestic_revenue'),'value_vnd_bn'].iloc[0]
            self.assertAlmostEqual(quarters.value.sum(),expected)

    def test_blank_publication_date_is_rejected(self):
        bad=self.raw.copy()
        bad.loc[0,'published_on']=pd.NaT
        with TemporaryDirectory() as directory:
            path=Path(directory)/'bad.csv'
            bad.to_csv(path,index=False)
            with self.assertRaisesRegex(ValueError,'availability date'):
                load_raw(path)


if __name__=='__main__':
    unittest.main()
