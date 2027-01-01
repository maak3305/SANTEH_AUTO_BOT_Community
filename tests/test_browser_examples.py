"""Keep the embedded browser examples in sync with the Python release."""
import ast
from pathlib import Path
import unittest

from community_bot import load_catalog
from presentation import summary

ROOT = Path(__file__).resolve().parents[1]


class BrowserExamples(unittest.TestCase):
    def test_sample_data(self):
        script = (ROOT / 'docs/app.js').read_text(encoding='utf-8')
        raw = script.split('const samples = ', 1)[1].split(';', 1)[0]
        examples = ast.literal_eval(raw.replace('null', 'None'))
        catalog = load_catalog(ROOT / 'examples/catalog.json')
        self.assertEqual(len(examples), len(catalog.rows))
        for index, row in enumerate(examples):
            lot = summary(catalog.rows[f'DEMO-{index + 1}'], True)
            self.assertEqual(row[2:6], [lot['year'], lot.get('_mileage_km'),
                                       lot.get('start_code'), lot['primary_damage']])
            self.assertEqual(row[7:9], [lot['condition'], lot['coverage']])
            self.assertEqual(lot['risk'], 'critical' if index == 1 else 'unknown')
