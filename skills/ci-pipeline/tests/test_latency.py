import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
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


class LatencyCliTests(unittest.TestCase):
    def invoke(self, runs, *, workflows=("CI",), status=0, **files):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "runs.json").write_text(json.dumps(runs))
            args = [sys.executable, str(SCRIPTS / "latency.py"), "runs.json", "--event", "pull_request"]
            for name in workflows:
                args.extend(["--workflow", name])
            for key, rows in files.items():
                path = root / f"{key}.json"
                path.write_text(json.dumps(rows))
                args.extend(["--" + key.replace("_", "-"), str(path)])
            result = subprocess.run(args, cwd=root, text=True, capture_output=True)
            self.assertEqual(result.returncode, status, result.stderr)
            return json.loads(result.stdout) if result.stdout else result.stderr

    def test_partial_revision_does_not_make_workflows_look_faster(self):
        rows = [run(1, "00:00", "00:08"), run(2, "00:01", "00:10", name="Build"),
                run(3, "00:00", "00:01", prs=[8])]
        report = self.invoke(rows, workflows=("CI", "Build"))
        self.assertEqual(report["p50_seconds"], 600)
        self.assertEqual(report["included"], 1)
        self.assertEqual(report["missing"][0]["prs"], [8])
        self.assertEqual(report["missing"][0]["workflows"], ["Build"])

    def test_unidentified_pr_runs_do_not_form_a_complete_revision(self):
        for branch in [None, "", " "]:
            with self.subTest(branch=branch):
                rows = [run(1, "00:00", "00:01", prs=[], headBranch=branch),
                        run(2, "00:00", "00:05", name="Build", prs=[], headBranch=branch)]
                report = self.invoke(rows, workflows=("CI", "Build"), status=1)
                self.assertEqual(report["counts"]["ambiguous_pr"], 1)
                self.assertIsNone(report["p50_seconds"])

    def test_external_cohort_detects_absent_revision_without_counting_a_fork(self):
        expected = [{"headSha": "a", "headBranch": "topic", "source": "owner/repo", "prs": [7]}]
        rows = [run(1, "00:00", "00:01", source="other/repo"),
                run(2, "00:00", "00:01", event="push")]
        report = self.invoke(rows, expected=expected, status=1)
        self.assertEqual(report["groups"], 1)
        self.assertEqual(report["outside_cohort"], 1)
        self.assertEqual(report["missing"], [{"source": "owner/repo", "branch": "topic",
                                              "prs": [7], "sha": "a", "workflows": ["CI"]}])
        self.assertIsNone(report["p90_seconds"])

    def test_expected_revisions_must_be_unambiguous(self):
        rev = {"headSha": "a", "headBranch": "topic", "source": "owner/repo", "prs": [7]}
        for expected in [[], [rev, rev], [dict(rev, prs=[7, 8])], [dict(rev, event="push")]]:
            with self.subTest(expected=expected):
                result = self.invoke([], expected=expected, status=2)
                self.assertIn("expected", result.lower())

    def test_comparison_requires_matching_input_modes_and_real_run_identity(self):
        row = run(1, "00:00", "00:01")
        for options in [dict(before_expected=[row]), dict(before=[row], expected=[row]),
                        dict(before=[dict(row, databaseId=None)]),
                        dict(before=[dict(row, workflowDatabaseId=0)])]:
            with self.subTest(options=options):
                result = self.invoke([row], status=2, **options)
                self.assertNotIn("Traceback", result)

    def test_conflicting_run_identity_cannot_weight_two_revisions(self):
        row = run(1, "00:00", "00:01")
        result = self.invoke([row, dict(row, headSha="b")], status=2)
        self.assertIn("run ID", result)

    def test_comparison_measures_after_minus_before_and_handles_zero_baseline(self):
        before = [run(1, "00:00", "00:00"), run(1, "00:00", "00:04", databaseId=2, headSha="b")]
        after = [run(1, "00:00", "00:03", databaseId=3, headSha="c"),
                 run(1, "00:00", "00:01", databaseId=4, headSha="d")]
        report = self.invoke(after, before=before)
        self.assertEqual(report["before"]["p90_seconds"], 240)
        self.assertEqual(report["after"]["p90_seconds"], 180)
        self.assertEqual(report["delta"]["p90"], {"seconds": -60, "percent": -25})
        self.assertEqual(report["delta"]["p50"], {"seconds": 60, "percent": None})

    def test_comparison_reports_incomparable_samples_without_deltas(self):
        after = [run(1, "00:00", "00:03")]
        before = run(1, "00:00", "00:04", databaseId=2, headSha="b")
        for rows, reason in [
            ([], "empty_before"),
            (after, "overlapping_runs"),
            ([dict(before, workflowDatabaseId=99)], "different_workflow_ids"),
            ([before, dict(before, workflowDatabaseId=42, databaseId=3)], "ambiguous_workflow_name"),
            ([before, run(1, "00:00", "00:01", headSha="c", conclusion="cancelled")], "excluded_before"),
        ]:
            with self.subTest(reason=reason):
                report = self.invoke(after, before=rows, status=1)
                self.assertIsNone(report["delta"])
                self.assertIn(reason, report["blockers"])

    def test_comparison_with_expected_revisions_detects_missing_run_after(self):
        before = run(1, "00:00", "00:04")
        after = run(1, "00:00", "00:01", databaseId=2, headSha="b")
        report = self.invoke([after], before=[before], expected=[after, dict(after, headSha="c")],
                             before_expected=[before], status=1)
        self.assertIn("excluded_after", report["blockers"])
        self.assertEqual(report["after"]["missing"][0]["sha"], "c")
        self.assertIsNone(report["delta"])
