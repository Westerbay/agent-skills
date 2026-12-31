import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).parents[1] / 'scripts/prepare_pr.py'


class GitHubTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.write_json('context.json', {'branch': 'feat/filter', 'headSha': 'a' * 40,
                                         'base': 'origin/main', 'baseSha': 'b' * 40, 'ui': False})

    def write_json(self, name, data):
        (self.root / name).write_text(json.dumps(data), encoding='utf-8')

    def cli(self, command, *args):
        return subprocess.run([sys.executable, SCRIPT, command, '--context', 'context.json', *args],
                              cwd=self.root, capture_output=True, encoding='utf-8')

    def test_render_checks_every_section_and_preserves_a_previous_output(self):
        body = self.root / 'body.md'
        body.write_text('reviewed', encoding='utf-8')
        for field in [{'description': 'FIXES: other/Repo#14'}, {'related': ['Closed #12']},
                      {'notes': ['Resolve: #12']}, {'notes': ['Fix https://github.com/x/y/issues/2']}]:
            with self.subTest(field=field):
                self.write_json('draft.json', {'title': 'Fix filters', 'description': 'Preserve filters.', **field})
                result = self.cli('render', '--content', 'draft.json', '--out', 'body.md')
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('auto-closing', result.stderr)
                self.assertEqual(body.read_text(encoding='utf-8'), 'reviewed')

    def test_authored_body_needs_one_exact_exception_per_closing_reference(self):
        draft = b'## Changes\r\nRelated to #9. Closes #12, resolves: org/other#12\r\n'
        (self.root / 'draft.md').write_bytes(draft)
        args = ['--body-file', 'draft.md', '--out', 'body.md']
        for token in ['#12', 'org/other#12']:
            result = self.cli('render', *args)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((self.root / 'body.md').exists())
            args.extend(['--allow-closing-issue', token])
        result = self.cli('render', *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.root / 'body.md').read_bytes(), draft)
        for token in ['*', '#9']:
            self.assertNotEqual(self.cli('render', *args, '--allow-closing-issue', token).returncode, 0)

    def verify(self, expected, observed):
        self.write_json('expected.json', expected)
        self.write_json('observed.json', observed)
        return self.cli('verify', '--expected', 'expected.json', '--observed', 'observed.json')

    def test_verify_matches_exact_open_draft_even_on_a_fork(self):
        url = 'https://github.com/app/reader/pull/21'
        expected = {'url': url, 'baseRefName': 'main', 'headRepository': 'contributor/reader'}
        observed = {'url': url, 'state': 'OPEN', 'isDraft': True, 'headRefName': 'feat/filter',
                    'baseRefName': 'main', 'baseRefOid': 'b' * 40, 'headRefOid': 'a' * 40,
                    'headRepositoryOwner': {'login': 'contributor'}, 'headRepository': {'name': 'reader'},
                    'closingIssuesReferences': []}
        result = self.verify(expected, observed)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)['verified'])
        for field, value in {'url': 'https://github.com/unrelated/reader/pull/21',
                             'state': 'CLOSED', 'isDraft': 1, 'headRefName': 'feat/search',
                             'headRepositoryOwner': {'login': 'app'}, 'headRepository': None,
                             'baseRefName': 'develop', 'baseRefOid': 'c' * 40, 'headRefOid': 'd' * 40,
                             'closingIssuesReferences': [{'url': 'https://github.com/app/reader/issues/1'}]}.items():
            with self.subTest(field=field):
                result = self.verify(expected, {**observed, field: value})
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn('Traceback', result.stderr)

    def test_verify_checks_requested_metadata_preserving_manual_additions(self):
        url = 'https://github.com/app/reader/pull/21'
        issue = 'https://github.com/app/reader/issues/8'
        expected = {'url': url, 'baseRefName': 'main', 'headRepository': 'app/reader',
                    'labels': ['bug'], 'assignees': ['lee'], 'reviewRequests': ['kai', 'app/web'],
                    'milestone': 'v2', 'projectItems': ['Roadmap'], 'closingIssuesReferences': [issue]}
        observed = {'url': url, 'state': 'OPEN', 'isDraft': True, 'headRefName': 'feat/filter',
                    'baseRefName': 'main', 'baseRefOid': 'b' * 40, 'headRefOid': 'a' * 40,
                    'headRepositoryOwner': {'login': 'app'}, 'headRepository': {'name': 'reader'},
                    'labels': [{'name': 'manual'}, {'name': 'bug'}], 'assignees': [{'login': 'lee'}],
                    'reviewRequests': [{'__typename': 'User', 'login': 'kai'},
                                       {'__typename': 'Team', 'slug': 'app/web'}],
                    'milestone': {'title': 'v2'}, 'projectItems': [{'title': 'Roadmap'}],
                    'closingIssuesReferences': [{'number': 8, 'url': issue}]}
        result = self.verify(expected, observed)
        self.assertEqual(result.returncode, 0, result.stderr)
        for field in ['labels', 'assignees', 'reviewRequests', 'milestone', 'projectItems', 'closingIssuesReferences']:
            with self.subTest(field=field):
                result = self.verify(expected, {k: v for k, v in observed.items() if k != field})
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(field, result.stderr)
        self.assertNotEqual(self.verify({**expected, 'label': ['bug']}, observed).returncode, 0)
        self.assertNotEqual(self.verify({**expected, 'labels': 'bug'}, observed).returncode, 0)
        self.assertNotEqual(self.verify(expected, {**observed, 'labels': [{'name': 'manual'}]}).returncode, 0)
