"""Measure complete CI revisions and compare two samples of the same workflows."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
import json
from math import ceil
from pathlib import Path


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("Missing or invalid timestamp")
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("Expected timezone-aware timestamps")
    return result


def revision_key(row):
    prs = row.get("prs", [])
    if not isinstance(prs, list) or any(type(pr) is not int or pr < 1 for pr in prs):
        raise ValueError("Invalid PR numbers")
    if not isinstance(row.get("headSha"), str) or not row["headSha"].strip():
        raise ValueError("Missing revision")
    for field in ("source", "headBranch"):
        if row.get(field) is not None and not isinstance(row[field], str):
            raise ValueError(f"Invalid revision field: {field}")
    return row.get("source"), tuple(sorted(prs)), row.get("headBranch"), row["headSha"]


def expected_keys(expected, event):
    if not expected:
        raise ValueError("Provide at least one expected revision")
    keys = {}
    for row in expected:
        key = revision_key(row)
        source, prs, branch, _ = key
        if row.get("event", event) != event or key in keys:
            raise ValueError("Wrong event or duplicate expected revision")
        if not (source or "").strip() or not (branch or "").strip() or (event == "pull_request" and len(prs) > 1):
            raise ValueError("Ambiguous expected revision")
        keys[key] = None
    return keys.keys()


def summarize(runs, event, workflows, expected=None):
    workflows = set(workflows)
    if not workflows or any(not name.strip() for name in workflows):
        raise ValueError("Provide the required workflow names")
    groups = defaultdict(list)
    for run in runs:
        if run["event"] != event or run["name"] not in workflows:
            continue
        for field in ("databaseId", "workflowDatabaseId"):
            if type(run.get(field)) is not int or run[field] < 1:
                raise ValueError(f"Expected a positive integer for {field}")
        groups[revision_key(run)].append(run)

    cohort = expected_keys(expected, event) if expected is not None else groups.keys()
    outside = len(groups.keys() - cohort)

    counts = Counter()
    samples = []
    missing = []
    workflow_ids = defaultdict(set)
    for key in cohort:
        source, prs, branch, sha = key
        rows = groups.get(key, [])
        revision = {"source": source, "prs": prs, "branch": branch, "sha": sha}
        absent = workflows.difference(row["name"] for row in rows)
        if absent:
            missing.append({**revision, "workflows": sorted(absent)})
            counts["missing_workflows"] += 1
            continue
        starts = [timestamp(r["createdAt"]) for r in rows]
        if event == "pull_request" and (
            not (source or "").strip() or len(prs) > 1 or
            (not prs and (not (branch or "").strip() or (max(starts) - min(starts)).total_seconds() > 60))
        ):
            counts["ambiguous_pr"] += 1
            continue
        if any(r["status"] != "completed" for r in rows):
            counts["incomplete"] += 1
            continue
        if any(r["conclusion"] not in {"success", "failure"} for r in rows):
            counts["cancelled_or_other"] += 1
            continue
        if len({r["workflowDatabaseId"] for r in rows}) != len(rows):
            counts["ambiguous_repeated_workflow"] += 1
            continue
        end = max(timestamp(r["updatedAt"]) for r in rows)
        if any(timestamp(r["updatedAt"]) < timestamp(r["createdAt"]) for r in rows):
            raise ValueError("Negative run duration")
        counts["with_retries"] += int(any(r["attempt"] > 1 for r in rows))
        counts["failed"] += int(any(r["conclusion"] == "failure" for r in rows))
        for row in rows:
            workflow_ids[row["name"]].add(row["workflowDatabaseId"])
        samples.append({**revision, "seconds": (end - min(starts)).total_seconds(),
                        "runs": sorted(r["databaseId"] for r in rows)})

    run_ids = [run_id for sample in samples for run_id in sample["runs"]]
    if len(set(run_ids)) != len(run_ids):
        raise ValueError("A run ID belongs to multiple workflows or revisions")
    samples.sort(key=lambda row: row["seconds"])

    def percentile(fraction):
        if samples:
            return samples[ceil(fraction * len(samples)) - 1]["seconds"]
        return None

    return {"event": event, "groups": len(cohort), "included": len(samples),
            "cohort": "expected" if expected is not None else "observed", "outside_cohort": outside,
            "workflows": sorted(workflows), "missing": sorted(missing, key=lambda row: row["sha"]),
            "workflow_ids": {name: sorted(ids) for name, ids in workflow_ids.items()},
            "run_ids": sorted(run_ids),
            "counts": dict(counts), "p50_seconds": percentile(.5),
            "p90_seconds": percentile(.9), "slowest": samples[-5:][::-1]}


def compare(before, after):
    blockers = []
    for label, sample in [("before", before), ("after", after)]:
        if not sample["included"]:
            blockers.append(f"empty_{label}")
        if sample["groups"] != sample["included"]:
            blockers.append(f"excluded_{label}")
    if set(before["run_ids"]).intersection(after["run_ids"]):
        blockers.append("overlapping_runs")
    if any(len(ids) > 1 for sample in (before, after) for ids in sample["workflow_ids"].values()):
        blockers.append("ambiguous_workflow_name")
    elif before["included"] and after["included"] and before["workflow_ids"] != after["workflow_ids"]:
        blockers.append("different_workflow_ids")

    delta = {}
    if not blockers:
        for metric in ("p50", "p90"):
            baseline = before[f"{metric}_seconds"]
            difference = after[f"{metric}_seconds"] - baseline
            delta[metric] = {"seconds": difference,
                             "percent": round(100 * difference / baseline, 2) if baseline else None}
    return {"before": before, "after": after, "blockers": blockers, "delta": delta or None}


def load_rows(path):
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError(f"{path}: expected a JSON array of objects")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--event", required=True)
    parser.add_argument("--workflow", action="append", required=True)
    parser.add_argument("--expected", type=Path, help="Independent list of expected revisions")
    parser.add_argument("--before", type=Path, help="Baseline runs for a before/after comparison")
    parser.add_argument("--before-expected", type=Path, help="Expected revisions for the baseline")
    args = parser.parse_args()
    if args.before_expected and not args.before:
        parser.error("--before-expected requires --before")
    if args.before and bool(args.expected) != bool(args.before_expected):
        parser.error("Supply both expected revision lists or neither")

    def measure(path, expected):
        return summarize(load_rows(path), args.event, args.workflow, load_rows(expected) if expected else None)

    try:
        after = measure(args.file, args.expected)
        report = compare(measure(args.before, args.before_expected), after) if args.before else after
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))
    if args.before and report["blockers"]:
        raise SystemExit("Cannot compare samples: " + ", ".join(report["blockers"]))
    if not after["included"]:
        raise SystemExit("No unambiguous completed revisions in sample")
