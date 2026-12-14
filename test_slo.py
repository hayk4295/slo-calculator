import io
import json
import pathlib
import subprocess
import sys
import unittest
from decimal import Decimal
from slo import calculate, parse_time

def calc(rows, target='99.9', **kwargs):
    return calculate(io.StringIO('timestamp,good,total\n' + rows), Decimal(target), **kwargs)

class Calculator(unittest.TestCase):
    def test_counts_weight_by_traffic_and_budget_floors(self):
        report = calc('2026-01-01T00:00:00Z,9999,10000\n2026-01-01T01:00:00Z,9,10')
        self.assertEqual(report['good'], 10008)
        self.assertEqual(report['budget_requests'], 10)
        self.assertEqual(report['remaining_requests'], 8)
        self.assertEqual(report['status'], 'met')

    def test_breach_and_zero_traffic(self):
        self.assertEqual(calc('2026-01-01T00:00:00Z,98,100')['status'], 'breach')
        self.assertIsNone(calc('2026-01-01T00:00:00Z,0,0')['actual_pct'])

    def test_end_is_exclusive(self):
        report = calc('2026-01-01T01:00:00Z,0,50', end=parse_time('2026-01-01T05:00:00+04:00'))
        self.assertEqual(report['status'], 'no_data')

    def test_duplicate_instants_and_bad_counts_rejected(self):
        with self.assertRaises(ValueError):
            calc('2026-01-01T00:00:00Z,4,5\n2026-01-01T04:00:00+04:00,4,5')
        with self.assertRaises(ValueError):
            calc('2026-01-01T00:00:00Z,9,5')

    def test_cli_sample(self):
        base = pathlib.Path(__file__).parent
        result = subprocess.run([sys.executable, str(base / 'slo.py'), str(base / 'sample.csv')], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout)['remaining_requests'], -1)
