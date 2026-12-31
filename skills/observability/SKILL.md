---
name: observability
description: Inspect a repository to decide what to monitor, audit telemetry gaps, design SLIs, SLOs, dashboards and alerts, or implement an authorized observability setup. Use for service reliability, instrumentation and monitoring plans. Route CI workflow timing and trigger analysis to ci-pipeline when available.
---

# Observability

Answer two questions first. Which failure would matter most to the people using
this system? How would someone responsible for it notice and respond?

Use the user's language. An audit, recommendation or setup plan is read-only.
For implementation, make scoped local changes and exercise them safely. Respect
existing access and authorization. Keep external writes, deployments, production
probes, fault injection against shared systems and real notifications separate.
No provider, agent, paid service or live account is required for analysis.

## Find the work the system must deliver

1. Establish the revision, scope and runtime. Read project instructions, manifests,
   launch commands, routes, consumers, schedules, infrastructure and tests. In a
   monorepo, map deployed units and shared dependencies. For a diff, follow changed
   behavior to its users. State what you sampled and what you could not inspect.
2. Walk a critical operation from its caller through the actual handlers, storage,
   dependencies, queues and retries to an observable outcome. Follow a failure path
   too. At each handoff, check what happens if one side succeeds and the other
   fails, or if the caller retries after an ambiguous timeout. A successful response
   may only mean the work was accepted. Look for wrong, late, duplicated or missing
   results even when every process is up.
3. Compare code and tests with any service promises, incident reports, existing
   instruments, exporters, collection rules, dashboards, alerts and runbooks.
   Follow a signal from emission through collection to a decision. A dependency
   in a manifest, a panel definition and a verified live measurement establish
   different things. If evidence ends at the repository, say so.
4. Rank journeys by user harm, reach, urgency, recoverability and current blind
   spots. Cite paths and symbols for each important judgment. Label assumptions.
   If a package has no running service, focus on caller-visible outcomes, release
   checks or integration hooks. Avoid adding a permanent monitoring stack by default.

## Choose signals that change a decision

Use Google's four golden signals for each relevant serving path. Adapt them to
the workload with [the measurement guide](references/measurement.md).

| Signal | What to examine |
| --- | --- |
| Latency | End-to-end time as experienced by the caller, including the tail. Separate successes from fast and slow failures. |
| Traffic | Demand in meaningful units, including expected work that never arrives. Separate unique operations from attempts. |
| Errors | Explicit failures, timeouts, semantic errors and missed deadlines among eligible outcomes. |
| Saturation | Which finite resource will limit useful work first? Check waiting, rejected work and remaining headroom against actual limits. |

Use an outside view of the user symptom and internal evidence to explain it.
For each priority gap, identify the exact measurement point, unit, dimensions,
existing or proposed source, affected decision and a way to prove coverage.
Prefer a small useful set. Explain what can wait. Respect existing conventions,
data boundaries, retention and cost. Keep secrets, personal data and raw payloads
out of telemetry and examples. Avoid unbounded metric and stream labels.

## Turn evidence into an operating plan

- Define a service level indicator (SLI) from the user promise. Specify eligible
  events, good events, exclusions, window, measurement delay and known bias.
  Distinguish an observed baseline from an agreed service level objective (SLO).
  Where targets are unknown, propose how to establish them and keep thresholds
  provisional. Do not invent traffic, ownership, incidents or live data.
- Use [dashboards and alerting](references/operations.md) for dashboard questions,
  alert routing, low traffic, missing data, recovery checks and a worked example.
  The optional [burn rate calculator](scripts/burn_rate.py) works offline with
  Python 3.10+ and supplied event counts. Never treat its result as permission to page.
- Start with the highest-impact blind spot and the smallest useful first change.
  For a setup request, show the path from instrument to collector, backend,
  dashboard and responder using the existing stack. Explain any missing link.
  Separate immediate coverage, follow-up diagnostics and deferred work.
- For authorized changes, reuse existing libraries, semantic conventions and config.
  Keep telemetry failure isolated from application behavior. Check overhead and
  roll back independently. Verify success, failure and signal loss with local
  fixtures. Check emitted values and labels, aggregation, alert firing and recovery
  where possible. Report any untested collection, query or notification path.

## Hand off a decision

Scale the answer to the request. A repository audit should let a maintainer pick
the first task without another discovery pass. Lead with the user impact, then
connect each finding to evidence, current coverage, the proposed instrument,
who would act and a concrete acceptance test. For a full plan, include the SLI
definitions, dashboards, alert policy and verification steps. Mark proposals,
unknowns and observed facts clearly. A useful conclusion can be that an existing
signal is enough or that no immediate alert is warranted.
