"""Exercise the calculator through its public CLI, including process exit codes."""

import json
from pathlib import Path
import subprocess
import sys
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'burn_rate.py'


class BurnRateTest(unittest.TestCase):
    def evaluate(self, exit_code=0, **overrides):
        options = dict(target='99.9', period='30d', budget_percent='2',
                       long='1h 9800 10000', short='5m 980 1000', min_short_events='100')
        options.update(overrides)
        command = [sys.executable, '-B', str(SCRIPT)]
        for key, value in options.items():
            command.extend(['--' + key.replace('_', '-'), *value.split()])
        run = subprocess.run(command, capture_output=True, text=True, timeout=10)
        self.assertEqual(run.returncode, exit_code, run.stderr)
        if exit_code == 2:
            self.assertFalse(run.stdout)
            self.assertNotIn('Traceback', run.stderr)
            return
        return json.loads(run.stdout)

    def test_sustained_failure(self):
        result = self.evaluate()
        self.assertEqual(result['threshold'], 14.4)
        self.assertEqual((result['long_rate'], result['short_rate']), (20, 20))
        self.assertEqual(result['result'], 'above')

    def test_recent_recovery_and_brief_spike(self):
        self.assertEqual(self.evaluate(short='5m 1000 1000')['result'], 'below_or_equal')
        self.assertEqual(self.evaluate(long='1h 9980 10000')['result'], 'below_or_equal')

    def test_threshold_equality_does_not_trigger(self):
        self.assertEqual(self.evaluate(long='1h 9856 10000')['result'], 'below_or_equal')
        self.assertEqual(self.evaluate(short='5m 2464 2500')['result'], 'below_or_equal')

    def test_slow_burn_uses_actual_period_and_windows(self):
        result = self.evaluate(long='360m 9800 10000', short='1800s 980 1000',
                               period='720h', budget_percent='5')
        self.assertEqual(result['threshold'], 6)
        self.assertEqual(result['result'], 'above')

    def test_quiet_or_empty_is_inconclusive(self):
        for long, short in [('1h 0 0', '5m 0 0'), ('1h 9800 10000', '5m 0 99')]:
            with self.subTest(short=short):
                result = self.evaluate(1, long=long, short=short)
                self.assertEqual(result['result'], 'insufficient')
                self.assertNotIn('short_rate', result)
        self.assertEqual(self.evaluate(short='5m 0 100')['result'], 'above')

    def test_reject_inconsistent_populations(self):
        for short in ['5m 0 201', '5m 9801 9900', '5m 9800 10001', '5m 10 5', '5m -1 5']:
            with self.subTest(short=short):
                self.evaluate(2, short=short)

    def test_invalid_or_unreachable_policy(self):
        cases = [dict(target='NaN'), dict(target='100'), dict(target='0'), dict(target='90'),
                 dict(period='10m'), dict(period='1month'), dict(budget_percent='0'),
                 dict(budget_percent='101'), dict(short='60m 98 100'), dict(min_short_events='0')]
        for case in cases:
            with self.subTest(case=case):
                self.evaluate(2, **case)


if __name__ == '__main__':
    unittest.main()
