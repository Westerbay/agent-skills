# From a user promise to a response

## Design a dashboard around questions

Start with the journey and a time range that makes the decision clear. Then
follow the flow into dependencies and constrained resources. For each panel
give its question, unit, data source, aggregation, filters, expected range or
comparison, empty-state behavior and next diagnostic step. Preserve time and
service filters when linking to traces or logs. Add release markers if available.
Check each query against the real metric names, types and label sets. Mark
untested queries as proposals.

For the [export example](measurement.md#a-delayed-export), a
first screen could show due volume, fraction on time, age of the last reconciliation,
oldest pending age and worker saturation. Drill into retries, write failures and
downstream latency when delivery degrades. Show falling demand separately from
missing measurements.

| Situation | How to tell | Response |
| --- | --- | --- |
| No eligible work | The independent source confirms an empty cohort and collection is fresh. | Show no eligible events. Leave the ratio undefined. |
| No data | The query succeeds but returns nothing. | Check collection, freshness, filters and source availability. |
| Missing subset | An expected region or worker group disappears. | Compare with independent inventory and account for planned scale-down. |
| Query error | Evaluation fails or times out. | Surface evaluation health separately. Route the failure to the monitoring owner. |
| Stale values | A frozen exporter keeps returning the previous value. | Compare event or watermark time with the expected cadence and ingestion delay. |

Test the chosen platform's behavior when series disappear and return. A resolved
alert caused by data eviction does not prove service recovery.

## Choose a proportionate response

- **Page** when user harm or imminent irreversible loss needs a specific action
  now. State the responder, urgency, first safe action and fallback. If any is
  unknown, surface the decision needed before enabling notifications.
- **Ticket** for slower deterioration with time to investigate during working
  hours. Keep diagnostic detail on a **dashboard** when no action follows.
- For each alert, give the failure, formula and population, grouping, windows,
  evidence behind the threshold, minimum volume, missing-data behavior, recovery
  rule, owner and runbook. Group duplicate symptoms. Cover maintenance windows
  and route shared causes without hiding distinct user impact.
- In the runbook, confirm impact independently, check recent changes, isolate
  the failure, offer a reversible mitigation within the responder's authority,
  state when to escalate and verify user recovery. Test firing, grouping and
  resolution locally with representative data before enabling a live route.

For a sparse nightly task, compare a verified deliverable with its scheduled
deadline and grace period. A late report may need a ticket or an immediate page
depending on its use. A ratio over five quiet minutes cannot answer that question.

## Evaluate a proposed SLO

For an event-based objective, let the SLI be good events divided by eligible
events. The allowed bad fraction is one minus the objective. Divide the observed
bad fraction by the allowed bad fraction to obtain the burn rate. A rate of 1
uses budget at the sustainable rate. Count the same population in both windows.
Use a long window for significance and a recent short window to confirm the
problem persists. Require both rates to exceed the same threshold for a pair.
Combine separate fast and slow pairs with OR, then deduplicate notifications.

A useful threshold for a pair is the chosen fraction of budget times the SLO
period divided by the long window. This uses a steady-traffic approximation for
event budgets. For irregular traffic, compute actual consumption from bad event
counts and the full period's eligible volume when available. Rate alone cannot
give the exact remaining budget.

### Offline calculation

This illustrative policy uses a 99.9% objective over 30 days. Spending 2% of
the budget in one hour corresponds to a threshold of 14.4. The example uses a
five-minute confirmation window and a sample floor of 100 recent events. Choose
these parameters with the service owner. Backtest using traffic and incident
history before adopting them.

From the skill directory, supply each window as duration, good count, eligible
count, ending at the same instant. Both counts must come from complete, trusted
measurements. The short window is contained in the long one.

```bash
python3 scripts/burn_rate.py --target 99.9 --period 30d --budget-percent 2 \
  --long 1h 9800 10000 --short 5m 980 1000 --min-short-events 100
```

Both rates are 20. The result is `above`. Change the short window to
`5m 1000 1000` and the result becomes `below_or_equal` because the recent
failure has stopped. A valid calculation exits 0 even when above the threshold.
Insufficient volume yields `insufficient` with exit 1. Invalid inputs exit 2.
The calculator uses integer event counts and fixed durations in seconds, minutes,
hours or days. It rejects inconsistent counts and thresholds that cannot be
exceeded even at 100% failure. For example, an objective of 90% limits the
maximum burn rate to 10. It cannot verify freshness, sampling, clock alignment or the
semantic meaning of an event. Missing telemetry requires separate handling.

## Sources

- [Google SRE Workbook, Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/)
- [Grafana dashboard best practices](https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/best-practices/)
- [Grafana Alerting, handling missing data](https://grafana.com/docs/grafana/latest/alerting/guides/missing-data/)
