"""Compute elapsed seconds across observed workflows for each tested revision."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
import json
from math import ceil
from pathlib import Path


def timestamp(value):
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("Expected timezone-aware timestamps")
    return result


def summarize(runs, event, workflows):
    groups = defaultdict(list)
    for run in runs:
        if run["event"] != event or run["name"] not in workflows:
            continue
        if not run["headSha"]:
            raise ValueError("Missing revision")
        prs = tuple(sorted(run.get("prs") or []))
        groups[(run.get("source"), prs, run.get("headBranch"), run["headSha"])].append(run)

    counts = Counter()
    samples = []
    for (source, prs, branch, sha), rows in groups.items():
        starts = [timestamp(r["createdAt"]) for r in rows]
        if event == "pull_request" and (
            not source or len(prs) > 1 or
            (not prs and (max(starts) - min(starts)).total_seconds() > 60)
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
        start = min(timestamp(r["createdAt"]) for r in rows)
        end = max(timestamp(r["updatedAt"]) for r in rows)
        if any(timestamp(r["updatedAt"]) < timestamp(r["createdAt"]) for r in rows):
            raise ValueError("Negative run duration")
        counts["with_retries"] += int(any(r["attempt"] > 1 for r in rows))
        counts["failed"] += int(any(r["conclusion"] == "failure" for r in rows))
        samples.append({"source": source, "prs": prs, "branch": branch, "sha": sha, "seconds": (end-start).total_seconds(),
                        "runs": sorted(r["databaseId"] for r in rows)})

    samples.sort(key=lambda row: row["seconds"])
    def percentile(fraction):
        if samples:
            return samples[ceil(fraction * len(samples)) - 1]["seconds"]
        return None

    return {"event": event, "groups": len(groups), "included": len(samples),
            "counts": dict(counts), "p50_seconds": percentile(.5),
            "p90_seconds": percentile(.9), "slowest": samples[-5:][::-1]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--event", required=True)
    parser.add_argument("--workflow", action="append", required=True)
    args = parser.parse_args()
    summary = summarize(json.loads(args.file.read_text()), args.event, args.workflow)
    print(json.dumps(summary, indent=2))
    if not summary["included"]:
        raise SystemExit("No unambiguous completed revisions in sample")
