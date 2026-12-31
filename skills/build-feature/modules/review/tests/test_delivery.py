import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).parents[1] / 'scripts/argus_tools.py'


class VerifyDeliveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / 'repo'
        self.repo.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
        self.git('init', '-b', 'main', '--template=')
        self.git('config', 'user.email', 'fixture@example.invalid')
        self.git('config', 'user.name', 'Test fixture')
        self.commit({'old': b'delete', 'shared': b'one\n2\n3\n4\n5\n6\n7\neight\n'})
        self.tasks = [{'kind': 'human-qa', 'id': 'accept'}]
        self.branches = {}
        self.review = self.root / 'review'

    def git(self, *args):
        return subprocess.run(['git', '-C', self.repo, *args], check=True,
                              capture_output=True, text=True, env=self.env).stdout.strip()

    def commit(self, changes):
        for name, data in changes.items():
            path = self.repo / name
            if data is None:
                path.unlink()
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
        self.git('add', '.')
        self.git('commit', '-m', 'test fixture')
        return self.git('rev-parse', 'HEAD')

    def task(self, name, changes, base='main'):
        self.git('switch', '-c', name, base)
        self.tasks.append({'kind': 'code', 'id': name, 'scope': list(changes),
                           'dependsOn': [] if base == 'main' else [base]})
        self.branches[name] = {'base': base, 'head': name, 'headSha': self.commit(changes)}

    def prepare(self, changes):
        self.git('switch', '-c', 'integrated', 'main')
        self.commit(changes)
        subprocess.run([sys.executable, '-B', SCRIPT, 'prepare', '--repo', self.repo, '--base', 'main',
                        '--branch', 'integrated', '--out', self.review], check=True, capture_output=True, env=self.env)

    def verify(self, *args, error=None):
        prd = self.root / 'prd.json'
        prd.write_text(json.dumps({'tasks': self.tasks}))
        branches = self.root / 'branches.json'
        branches.write_text(json.dumps(self.branches))
        run = subprocess.run([sys.executable, '-B', SCRIPT, 'verify-delivery', '--repo', self.repo,
                              '--manifest', self.review / 'manifest.json', '--prd', prd,
                              '--branches', branches, *args], capture_output=True, text=True, env=self.env)
        if error is not None:
            self.assertNotEqual(run.returncode, 0)
            self.assertIn(error, run.stderr)
            self.assertEqual(run.stdout, '')
            return
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def test_orders_replay_stacks_and_independent_changes_without_writing_source(self):
        one = b'ONE\n2\n3\n4\n5\n6\n7\neight\n'
        eight = b'one\n2\n3\n4\n5\n6\n7\nEIGHT\n'
        self.task('A', {'shared': one, 'asset': b'\x00\x01'})
        self.task('B', {'asset': b'\x00\x02', 'old': None}, base='A')
        self.task('C', {'shared': eight})
        self.task('D', {'package-lock.json': b'{}'})
        self.prepare({'shared': one.replace(b'eight', b'EIGHT'), 'asset': b'\x00\x02',
                      'old': None, 'package-lock.json': b'{}'})
        (self.repo / 'shared').write_bytes(b'uncommitted')
        self.git('add', 'shared')
        (self.repo / 'other').write_bytes(b'untracked')
        before = self.git('show-ref'), self.git('count-objects'), self.git('status', '--short')
        result = self.verify()
        self.assertEqual(result['orders'], 12)
        self.assertEqual(result['tree'], self.git('rev-parse', 'integrated^{tree}'))
        self.assertEqual(result['excluded'], ['package-lock.json'])
        self.assertEqual(before, (self.git('show-ref'), self.git('count-objects'), self.git('status', '--short')))
        self.verify('--max-merges', '1', error='limit')

    def test_missing_and_duplicate_changes_cannot_look_like_a_complete_split(self):
        self.task('A', {'one': b'1'})
        self.task('B', {'one': b'1', 'two': b'2'})
        self.prepare({'one': b'1', 'two': b'2'})
        self.verify(error='duplicate')
        del self.branches['B']
        self.verify(error='exactly')
        self.tasks.pop()
        self.verify(error='two')

    def test_rejects_moved_heads_bases_and_saved_patch_edits(self):
        self.task('A', {'new': b'new'})
        self.prepare({'new': b'new'})
        patch = self.review / 'diff.patch'
        original = patch.read_bytes()
        patch.write_bytes(original + b'altered')
        self.verify(error='patch differs')
        patch.write_bytes(original)
        for ref in ['A', 'integrated', 'main']:
            self.git('switch', ref)
            self.commit({'change': b'unreviewed'})
            self.verify(error=f'Stale commit for {ref}')

    def test_wrong_base_cycle_and_bad_stack_are_rejected(self):
        self.task('A', {'first': b'1'})
        self.task('B', {'second': b'2'})
        self.prepare({'first': b'1', 'second': b'2'})
        self.tasks[-1]['dependsOn'] = ['A']
        self.verify(error='dependency stack')
        self.branches['B']['base'] = 'A'
        self.verify(error='does not descend')
        self.tasks[-2]['dependsOn'] = ['B']
        self.verify(error='cycle')
        self.tasks[-2]['dependsOn'] = ['accept']
        self.verify(error='CODE dependencies')

    def test_swapping_task_ownership_fails_despite_identical_combined_tree(self):
        self.task('A', {'first': b'1'})
        self.task('B', {'second': b'2'})
        self.prepare({'first': b'1', 'second': b'2'})
        self.branches['A'], self.branches['B'] = self.branches['B'], self.branches['A']
        self.verify(error='scope')

    def test_unverified_scope_and_non_branch_review_do_not_pass(self):
        self.task('A', {'first': b'1'})
        self.prepare({'first': b'1'})
        self.tasks[-1]['scope'] = ['*']
        self.verify(error='nonliteral scope')
        manifest = self.review / 'manifest.json'
        data = json.loads(manifest.read_text())
        data['mode'] = 'staged'
        manifest.write_text(json.dumps(data))
        self.verify(error='committed branch')

    def test_exclusion_overrides_parent_scope_only_at_path_boundaries(self):
        changes = {'src/private/file': b'data'}
        self.task('A', changes)
        self.prepare(changes)
        self.tasks[-1].update(scope=['src/'], forbiddenScope=['src/private/'])
        self.verify(error='src/private/file')
        self.tasks[-1]['forbiddenScope'] = ['src/priv']
        self.assertEqual(self.verify()['orders'], 1)

    def test_move_into_excluded_directory_keeps_source_deletion_in_review(self):
        changes = {'old': None, 'generated/new': b'delete'}
        self.task('A', changes)
        self.prepare(changes)
        manifest = json.loads((self.review / 'manifest.json').read_text())
        self.assertEqual(manifest['files'], ['old'])
        self.assertIn('--- a/old', (self.review / 'diff.patch').read_text())
        self.assertEqual(self.verify()['excluded'], ['generated/new'])

    def test_conflict_blocks_every_order_claim(self):
        self.task('A', {'shared': b'ours'})
        self.task('B', {'shared': b'theirs'})
        self.prepare({'shared': b'manual resolution'})
        self.verify(error='conflict')

    def test_compare_full_tree_even_when_patch_excludes_every_change(self):
        self.task('A', {'package-lock.json': b'one'})
        self.prepare({'package-lock.json': b'two'})
        self.assertEqual((self.review / 'diff.patch').read_bytes(), b'')
        self.verify(error='package-lock.json')

    def test_reject_transient_files_absent_from_review(self):
        self.task('A', {'extra': b'unreviewed', 'feature': b'ok'})
        self.task('B', {'extra': None}, base='A')
        self.prepare({'feature': b'ok'})
        self.verify(error='extra')


if __name__ == '__main__':
    unittest.main()
