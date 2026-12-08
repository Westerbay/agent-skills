import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from latency import summarize


def run(number, start, end, **changes):
    return dict(dict(name="CI", workflowDatabaseId=number, databaseId=number,
                     source="owner/repo", prs=[7], headSha="a", headBranch="topic",
                     event="pull_request", status="completed", conclusion="success",
                     createdAt=f"2026-01-01T{start}:00Z", attempt=1,
                     updatedAt=f"2026-01-01T{end}:00Z"), **changes)


class LatencyTests(unittest.TestCase):
    def test_overlapping_workflows_and_retry(self):
        rows = [run(1, "00:00", "00:08"),
                run(2, "00:01", "00:18", attempt=2, conclusion="failure"),
                run(3, "00:20", "00:21", prs=[8], conclusion="cancelled")]
        report = summarize(rows, "pull_request", ["CI"])
        self.assertEqual(report["p50_seconds"], 1080)
        self.assertEqual(report["included"], 1)
        self.assertEqual(report["counts"]["failed"], 1)
        self.assertEqual(report["counts"]["with_retries"], 1)

    def test_distinct_prs_with_same_branch_and_sha(self):
        rows = [run(1, "00:00", "00:01"), run(2, "08:31", "08:32", prs=[8])]
        report = summarize(rows, "pull_request", ["CI"])
        self.assertEqual(report["p90_seconds"], 60)
        for row in rows:
            row["prs"] = []
        self.assertEqual(summarize(rows, "pull_request", ["CI"])["included"], 0)
