# Choosing measurements from code

## Trace the outcome

Start with a user promise in a test, product document or public API. Search for
its entry point, then trace one real path. Inspect timeouts, retries, fallbacks,
acknowledgements, transaction boundaries and cleanup. Find the last durable state
or visible result. Check whether a client, edge proxy or independent reconciliation
could detect requests the application never sees.

| Workload | Useful boundary and measurement | Common blind spot |
| --- | --- | --- |
| Web or mobile flow | Measure successful completion and time from user intent to usable result. Break out client errors, release and affected platform where safe. | A fast API can still leave a blank screen. Consent, offline clients and sampling bias affect coverage. |
| HTTP or RPC service | Count eligible operations and classified outcomes at the caller boundary. Time the distribution by operation and outcome. Check connection pool wait and rejected work. | Expected validation errors differ from a bad deployment rejecting valid input. A status code alone cannot decide. |
| Queue or stream | Compare unique accepted jobs with durable, timely completions. Measure oldest outstanding age, lag, retries, terminal failures and consumer capacity. | Acknowledgement can precede a failed write. A completed-only timer hides stuck work. |
| Scheduled task or data pipeline | Compare expected runs with verified output, source watermark, completeness and correctness. Record last success from outside the failing job when possible. | The job may never start or may succeed with yesterday's input. Account for time zones, holidays and allowed lateness. |
| Database, cache or external API | Time calls from the client, count timeouts, retries and fallbacks. Check locks, throttling, pool wait or quota headroom. | Aggregate CPU can hide a hot partition. A cache miss matters when it degrades the journey or pressures a resource. |
| Library or CLI | Check caller-visible failures, duration, exit status, output validity and supported versions in representative integrations. | A local tool rarely justifies collecting usage from users. Prefer offline tests or opt-in hooks owned by the caller. |

Use RED (rate, errors, duration) on service boundaries and USE (utilization,
saturation, errors) on constrained resources. Connect an indicator to a plausible
failure. For example, compare queue age with the delivery deadline and service
rate with arrivals before recommending more workers.

## Specify an instrument

Give proposed names as examples until you find the actual schema. Reuse an existing
measurement if its units, population and collection path match.

- Use counters for events, gauges for current state or timestamps, histograms for
  distributions. Declare units. Aggregate compatible counts across instances before
  computing ratios. For counters, handle resets per series before aggregation.
  Avoid averaging percentiles. With classic histograms keep bucket boundaries
  compatible across replicas and include a boundary at the latency objective.
- Use structured logs for discrete events and traces for the path through services.
  Correlate with approved trace identifiers in restricted fields, outside metric
  and indexed log labels. Propagate context across HTTP and asynchronous boundaries
  where trusted. For batches or fan-in consider span links. Review incoming context
  at trust boundaries. Sample diagnostic detail separately from SLI counts.
- Use bounded dimensions such as route template, operation, region or outcome class.
  Estimate series growth by multiplying possible values, replicas and histogram
  components. Raw paths, IDs and error messages can grow without bound. Allowlist
  fields at the source. Check headers, query strings, exceptions, baggage, log
  enrichment and exports for accidental disclosure. Apply retention and access limits.
- Inspect sample loss, dropped exports, collector backlog, scrape targets and clock
  skew. Check that outages of the monitored service do not also erase the only
  measurement of its outage. Exercise a safe synthetic transaction when authorized,
  keep it distinguishable from organic traffic and avoid real side effects.

## A delayed export

Suppose an endpoint returns 202 after accepting an export. A worker retries the job
and writes the output elsewhere. Users expect a readable file within ten minutes.

Use the durable acceptance ledger to select unique exports whose deadlines fall
inside the reporting window. Count one good event if a readable file was available
to the intended caller by its deadline. Specify how cancellations and corrections
are treated. Check missed requests before acceptance with a separate admission
indicator. Preserve missing completions in the denominator. Wait for the agreed
reporting delay before finalizing a cohort and account for late telemetry.

An independent reconciler can compare deadlines with delivery receipts or a safe
readability check. Emit one classification per due export using durable deduplication
and bounded outcomes. For example, use a counter named `export_due_total` with
`outcome` values `on_time`, `late`, `invalid` and `missing`. Count all four in
the denominator. Track reconciliation freshness independently. Keep job IDs in
the durable store. A separate oldest-pending gauge gives earlier warning and a
worker timer helps diagnose slowness. Neither measures the promised outcome alone.

Test with a quick success, two retries ending in one success, an unreadable file
and a stuck job. After all four deadlines, expect two good exports out of four.
Stop reconciliation in a fixture and check that stale evidence is visible.

## Sources

- [Google SRE, Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/)
- [Google SRE Workbook, Implementing SLOs](https://sre.google/workbook/implementing-slos/)
- [Prometheus instrumentation](https://prometheus.io/docs/practices/instrumentation/) and [histograms](https://prometheus.io/docs/practices/histograms/)
- [OpenTelemetry context propagation](https://opentelemetry.io/docs/concepts/context-propagation/) and [handling sensitive data](https://opentelemetry.io/docs/security/handling-sensitive-data/)
- [Grafana Loki label cardinality](https://grafana.com/docs/loki/latest/get-started/labels/cardinality/)
