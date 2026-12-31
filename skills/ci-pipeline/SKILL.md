---
name: ci-pipeline
description: Audit, redesign, optimize or implement CI/CD workflows using actual timings, trigger coverage, cache boundaries and release safety. Use for slow pipelines, misrouted or skipped jobs, unreliable merge checks, redundant builds and artifact promotion. A request for an audit or proposal stays read-only.
---

# CI/CD pipeline engineering

Use the user's language. Establish whether the request is diagnosis, a proposal,
implementation, or publication with hosted verification. Follow the repository's
instructions and preserve local changes. Keep authorization for Git publication,
infrastructure changes, credentials, billing, merges and deployments distinct.
Never deploy to measure a pipeline.

## Establish a baseline

1. Resolve the requested repository, current default branch and exact revision.
   Inspect workflows, shared actions, package scripts, build contexts, lockfiles,
   fixture owners, release scripts, documentation and actual required checks.
   Compare the documented merge gate with what the provider enforces.
2. Sample recent runs across representative paths. Separate PR, merge queue,
   push, maintenance and release events. Group workflows for one tested revision.
   Include failures, identify retries and cancellations, and state exclusions.
   Inspect slow, typical and failed runs by job and step. Use only safe metadata
   and redacted excerpts. Never paste credentials or whole private logs.
3. Measure creation to completion, queue delay, time to first actionable result,
   longest dependent chain and total runner minutes separately. Parallel durations
   overlap. Reruns may include human waiting time. Split cold and warm builds
   using actual cache hits. Separate runner classes in cost comparisons.
4. Check changes that look cheap but trigger expensive work. Replay routing
   against real diffs. Trace what each consumer builds and downloads, comparing
   concrete output identifiers before calling a build redundant.

For GitHub Actions, collect a bounded sample in a scratch directory outside the
checkout. Replace OWNER/REPO and select the relevant workflow names. The
standard-library helper takes metadata only and makes no network requests.

```sh
gh api 'repos/OWNER/REPO/actions/runs?event=pull_request&per_page=100' --jq '[.workflow_runs[] | {databaseId:.id, workflowDatabaseId:.workflow_id, name, headSha:.head_sha, headBranch:.head_branch, source:.head_repository.full_name, prs:[.pull_requests[].number], event, status, conclusion, attempt:.run_attempt, createdAt:.created_at, updatedAt:.updated_at}]' > runs.json
python3 "$SKILL_DIR/scripts/latency.py" runs.json --event pull_request --workflow CI
gh run view RUN_ID -R OWNER/REPO --json jobs,createdAt,updatedAt,attempt
```

Set `SKILL_DIR` to this skill's directory. Repeat `--workflow` for names **required
together** on every sampled revision. Split different routing rules into separate
samples. Use unique workflow names and positive numeric workflow and run IDs.
For another provider, map equivalent metadata or calculate the values directly.

### Check coverage and compare samples

By default, the sample covers revisions with at least one selected run. To find
revisions with **no** selected run, supply `--expected` from independent trigger
records or the reviewed changes that should have run. Use a JSON array like this
with actual values from the same event and window.

```json
[{"source":"OWNER/REPO","headBranch":"feature","headSha":"abc123","prs":[7]}]
```

Match the source repository (including forks), branch, full SHA and PR numbers
exactly. Use `prs: []` when absent. PRs without numbers need a known source and
branch, with at most one minute between triggers in the group. `outside_cohort` counts other observed groups.
For each expected revision, `missing` lists names absent from the sample.
Verify pagination, event filters, omitted PR numbers and routing before
concluding a trigger failed. A truncated API page can also produce a gap.

```sh
python3 "$SKILL_DIR/scripts/latency.py" after.json --event pull_request \
  --workflow CI --workflow Build --before before.json \
  --expected after-revisions.json --before-expected before-revisions.json
```

Use the same target repository and equivalent workloads in both windows.
Supply both revision lists or omit both. Each sample reports nearest-rank p50
and p90 elapsed seconds from earliest creation through latest update. Failures
and retries count. Check their rates, sample sizes, cache conditions and runner
classes before attributing a change to the pipeline. Negative deltas mean faster
completion. A zero baseline yields a null percentage.

Missing workflows, repeated workflow IDs within a revision, ambiguous PRs,
ongoing runs and cancellations exclude the revision. A single sample still reports
the usable subset. A comparison with any exclusions, empty samples, overlapping
run IDs or inconsistent workflow IDs returns both reports with `delta: null`,
`blockers` and exit code 1. A single empty sample also exits 1.

### Investigate the critical path

Use [job timestamps](https://docs.github.com/en/rest/actions/workflow-jobs)
from one attempt. Reconstruct the actual dependency graph including matrix
jobs. From the last required result, trace the latest finishing prerequisite
at each step. Separate runtime from gaps between readiness and start. Count a
gap as runner queue time only when scheduling evidence rules out approvals,
concurrency limits and other waits. Report unavailable evidence explicitly.

## Design around the observed constraints

- Map old checks to new owners, commands, inputs, outputs, trust level, timeouts
  and failure diagnostics. Preserve requirements such as every hardware scenario
  on relevant PRs. Demonstrate identical or improved test discovery by identity.
- Plan from the tree actually tested against its event-specific base. Include
  both paths of renames, deletions, shared packages, generated contracts, lockfiles,
  tooling and mixed changes. Unknown inputs and unavailable history expand coverage.
  Test documentation-only, direct pushes, merge queue, forks and missing receipts.
- Start one stable required gate on every applicable revision. Instantiate only
  selected work with nonempty dynamic matrices or equivalent provider primitives.
  Give each job a stable descriptive name. Fail closed on missing, skipped, failed,
  duplicate or cancelled required results. Exercise a failing prerequisite.
  Cancel superseded PRs without interrupting deployment or migrations.
- Split the measured bottleneck. Balance shards by historical durations, cap
  concurrent workers and isolate ports, databases, VM disks and test state.
  Merge diagnostics across shards. Measure queue and cost before adding machines.
- Distinguish pinned tool images, best-effort dependency caches and exact run
  artifacts. Key by architecture, toolchain, ABI, lockfiles and build profile.
  Check restore and export costs. Verify digest, permissions and retention on
  retry. Never promote untrusted PR caches, scripts or binaries to privileged jobs.
- Produce immutable release artifacts from trusted validated revisions. Verify
  source identity, provenance, approvals and environment-specific inputs before
  promotion. Preserve explicit migration ordering, health checks, recovery and
  signing boundaries. Keep security failures visible with narrowly scoped,
  reviewed, expiring exceptions.

## Verify and deliver

Give a proposal with evidence links, targets, trade-offs, rollout order and
rollback conditions. Stop there for read-only requests. For authorized changes,
implement small reviewable slices. Test the planner, gate, actual workflow syntax
and scripts. Check pinned actions against official upstream sources. Exercise
failure paths, malformed outputs and cache misses. Use isolated local fixtures.

For requested PRs, verify each exact base, head SHA and diff. Track hosted runs
on each final SHA through completion, investigate failures and recheck after
fixes. Distinguish external approval, missing runner capacity and provider
restrictions from test failures. Report links, timings, coverage and residual
risks. Compare equivalent scopes and workloads. A single green run is evidence
for that revision, never a measured percentile improvement.
