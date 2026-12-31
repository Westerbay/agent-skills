"""Evaluate one pair of SLO burn windows from complete, aligned event counts."""

import argparse
from fractions import Fraction
import json
import re


def duration(value):
    match = re.fullmatch(r'([1-9][0-9]{0,8})([smhd])', value)
    if not match:
        raise ValueError('Use positive durations such as 5m, 1h or 30d')
    return int(match[1]) * {'s': 1, 'm': 60, 'h': 3600, 'd': 86400}[match[2]]


def proportion(value):
    if not re.fullmatch(r'[0-9]{1,3}(?:\.[0-9]{1,12})?', value):
        raise ValueError('Use a decimal percentage such as 99.9')
    return Fraction(value) / 100


def window(values):
    length, good, total = values
    good, total = int(good), int(total)
    if not 0 <= good <= total:
        raise ValueError('Require 0 <= good <= eligible in each window')
    return duration(length), total - good, total


def calculate(args):
    target = proportion(args.target)
    budget = proportion(args.budget_percent)
    if not (0 < target < 1 and 0 < budget <= 1):
        raise ValueError('Require target in (0, 100) and budget percentage in (0, 100]')
    period = duration(args.period)
    long_s, long_bad, long_total = window(args.long)
    short_s, short_bad, short_total = window(args.short)
    if not short_s < long_s <= period:
        raise ValueError('Require short window < long window <= SLO period')
    if not 0 <= long_bad - short_bad <= long_total - short_total:
        raise ValueError('Both good and bad short-window counts must fit inside the long window')
    if args.min_short_events < 1:
        raise ValueError('Minimum recent event count must be positive')

    threshold = budget * period / long_s
    if threshold >= 1 / (1 - target):
        raise ValueError('Threshold cannot be exceeded even if every eligible event fails')
    report = {'threshold': float(threshold), 'recent_events': short_total}
    if short_total < args.min_short_events:
        return dict(report, result='insufficient')

    # Decide using exact fractions so values on the boundary do not trigger.
    long_rate = Fraction(long_bad, long_total) / (1 - target)
    short_rate = Fraction(short_bad, short_total) / (1 - target)
    exceeded = long_rate > threshold and short_rate > threshold
    return dict(report, long_rate=float(long_rate), short_rate=float(short_rate),
                result='above' if exceeded else 'below_or_equal')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', required=True, help='Objective as a percentage, e.g. 99.9')
    parser.add_argument('--period', required=True, help='Fixed SLO period, e.g. 30d')
    parser.add_argument('--budget-percent', required=True, help='Budget percentage for the long window')
    for option in ('--long', '--short'):
        parser.add_argument(option, required=True, nargs=3, metavar=('DURATION', 'GOOD', 'ELIGIBLE'))
    parser.add_argument('--min-short-events', required=True, type=int, help='Recent volume floor')
    args = parser.parse_args()
    try:
        report = calculate(args)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(report))
    return 1 if report['result'] == 'insufficient' else 0


if __name__ == '__main__':
    raise SystemExit(main())
