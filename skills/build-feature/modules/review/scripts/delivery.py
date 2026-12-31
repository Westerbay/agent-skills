"""Read-only delivery checks for committed, independent or stacked task branches."""
from functools import cache, partial
from graphlib import TopologicalSorter
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory


def unique_keys(pairs):
    entries = dict(pairs)
    if len(entries) != len(pairs):
        raise ValueError('Duplicate JSON key in delivery inputs')
    return entries


def literal_scope(value):
    path = value.strip().replace('\\', '/').removeprefix('./').rstrip('/')
    if any(c in path for c in ':*?[]{}<>|"!') or any(part in ('', '.', '..') for part in path.split('/')):
        raise ValueError(f'Cannot verify nonliteral scope: {value!r}')
    return path


def in_scope(path, roots):
    return any(path == root or path.startswith(root + '/') for root in roots)


def task_plan(prd):
    graph, scopes = {}, {}
    seen = set()
    for task in prd['tasks']:
        name = task['id']
        if not isinstance(name, str) or not name or name in seen:
            raise ValueError(f'Invalid or repeated task ID: {name}')
        seen.add(name)
        if task['kind'] == 'human-qa':
            continue
        parents = task['dependsOn']
        if (task['kind'] != 'code' or not isinstance(parents, list)
                or not all(isinstance(item, str) for item in parents) or len(set(parents)) != len(parents)):
            raise ValueError(f'{name}: invalid CODE task or dependencies')
        scope = task['scope']
        forbidden = task.get('forbiddenScope', [])
        if (not isinstance(scope, list) or not scope or not isinstance(forbidden, list)
                or not all(isinstance(item, str) for item in scope + forbidden)):
            raise ValueError(f'{name}: expected literal file or subtree scope')
        scopes[name] = ({literal_scope(item) for item in scope}, {literal_scope(item) for item in forbidden})
        graph[name] = set(parents)
    if not graph or any(parents - graph.keys() for parents in graph.values()):
        raise ValueError('Expected CODE tasks with only known CODE dependencies')
    return graph, scopes


def verify_refs(source, manifest, graph, branches):
    def pinned(ref, sha, *, branch=True):
        if not isinstance(ref, str) or not ref or ref.startswith('-'):
            raise ValueError(f'Invalid ref: {ref}')
        if branch:
            full = source('rev-parse', '--symbolic-full-name', '--verify', '--end-of-options', ref).strip()
            if not full.startswith(('refs/heads/', 'refs/remotes/')):
                raise ValueError(f'Expected an unambiguous branch: {ref}')
        actual = source('rev-parse', '--verify', '--end-of-options', f'{ref}^{{commit}}').strip()
        if sha != actual:
            raise ValueError(f'Stale commit for {ref}. Recheck the reviewed snapshot and task pins.')
        return actual

    base = pinned(manifest['base'], manifest['baseSha'])
    reviewed = pinned(manifest['branch'], manifest['headSha'], branch=False)
    if source('merge-base', base, reviewed).strip() != base:
        raise ValueError('The cumulative review must descend from the exact delivery base')
    if not isinstance(branches, dict) or set(branches) != set(graph):
        raise ValueError('Branch map must cover exactly the approved CODE tasks')
    targets = {manifest['base']: (base, set())}
    commits = {}
    for task in TopologicalSorter(graph).static_order():
        item = branches[task]
        if not isinstance(item, dict) or set(item) != {'base', 'head', 'headSha'}:
            raise ValueError(f'{task}: provide base, head and headSha')
        head = pinned(item['head'], item['headSha'])
        allowed = {branches[dep]['head'] for dep in graph[task]} or {manifest['base']}
        if item['base'] not in allowed:
            raise ValueError(f'{task}: base does not match the approved dependency stack')
        parent, chain = targets[item['base']]
        if not graph[task] <= chain:
            raise ValueError(f'{task}: branch stack is missing prerequisites {sorted(graph[task] - chain)}')
        if item['head'] in targets or source('merge-base', parent, head).strip() != parent:
            raise ValueError(f'{task}: repeated branch or head does not descend from its declared base')
        targets[item['head']] = (head, chain | {task})
        commits[task] = (parent, head)
    return base, reviewed, commits


def replay(git, base, reviewed, graph, scopes, commits, budget):
    """Model squash delivery by replaying each task on its declared base."""
    def changes(before, after):
        # Disabling renames counts both sides. NUL separation preserves arbitrary filenames.
        rows = git('diff', '--no-renames', '--no-ext-diff', '--no-textconv', '--numstat', '-z', before, after)
        delta = {}
        for row in filter(None, rows.split('\0')):
            added, deleted, path = row.split('\t', 2)
            delta[path] = (added, deleted)
        return delta

    expected = git('rev-parse', f'{reviewed}^{{tree}}').strip()
    deltas = {task: changes(*pair) for task, pair in commits.items()}
    reviewed_paths = changes(base, reviewed).keys()
    for task, delta in deltas.items():
        if not delta:
            raise ValueError(f'{task}: empty delivery')
        allowed, forbidden = scopes[task]
        outside = [path for path in delta if not in_scope(path, allowed) or in_scope(path, forbidden)]
        if outside:
            raise ValueError(f'{task}: outside approved scope {sorted(outside)}')
        extra = delta.keys() - reviewed_paths
        if extra:
            raise ValueError(f'{task}: unreviewed paths {sorted(extra)}')
    merges = 0

    @cache
    def visit(done, tree):
        nonlocal merges
        if len(done) == len(graph):
            if tree != expected:
                paths = git('diff', '--name-only', '--no-renames', tree, expected)
                raise ValueError(f'Delivery differs from reviewed tree:\n{paths}')
            return 1
        orders = 0
        for task, parents in graph.items():
            if task in done or not parents <= done:
                continue
            merges += 1
            if merges > budget:
                raise ValueError('Simulation limit exceeded. Remaining orders are unverified.')
            parent, head = commits[task]
            try:
                result = git('merge-tree', '--write-tree', '--no-messages', f'--merge-base={parent}', tree, head).strip()
            except ValueError as error:
                raise ValueError(f'{task}: conflict or merge-tree failed after {sorted(done)}: {error}') from error
            if changes(tree, result) != deltas[task]:
                raise ValueError(f'{task}: duplicate or altered contribution after {sorted(done)}')
            orders += visit(done | {task}, result)
        return orders

    orders = visit(frozenset(), git('rev-parse', f'{base}^{{tree}}').strip())
    return {'orders': orders, 'merges': merges, 'tree': expected}


def verify_delivery(args, manifest, git, review_diff):
    if manifest['mode'] != 'branch':
        raise ValueError('Expected a committed branch review. Compare local checkpoints separately.')
    graph, scopes = task_plan(json.loads(args.prd.read_text(encoding='utf-8'), object_pairs_hook=unique_keys))
    branches = json.loads(args.branches.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
    if not 1 <= args.max_merges <= 4096 or len(graph) > 128:
        raise ValueError('Simulation limit: up to 128 tasks and 1 to 4096 merges')
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_NO_REPLACE_OBJECTS='1', GIT_NO_LAZY_FETCH='1', GIT_ALLOW_PROTOCOL='')
    source = partial(git, args.repo, env=env)
    base, reviewed, commits = verify_refs(source, manifest, graph, branches)
    files, kept, patch = review_diff(source, [f'{base}...{reviewed}'])
    patch_bytes = patch.encode('utf-8', errors='surrogateescape')
    excluded = [name for name in files if name not in kept]
    if (hashlib.sha256(patch_bytes).hexdigest() != manifest['patchDigest']
            or args.manifest.with_name('diff.patch').read_bytes() != patch_bytes
            or manifest['files'] != kept or manifest['excluded'] != excluded):
        raise ValueError('Review manifest or patch differs from the committed snapshot')

    # merge-tree writes objects. Isolate those writes and avoid custom merge drivers.
    objects = source('rev-parse', '--path-format=absolute', '--git-path', 'objects').removesuffix('\n')
    if '\n' in objects or '\r' in objects:
        raise ValueError('Unsupported object database path')
    fmt = source('rev-parse', '--show-object-format').strip()
    with TemporaryDirectory() as tmp:
        isolated = partial(git, tmp, env=dict(env, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1'))
        isolated('init', '--bare', '--template=', f'--object-format={fmt}')
        (Path(tmp) / 'objects/info/alternates').write_bytes(os.fsencode(objects) + b'\n')
        result = replay(isolated, base, reviewed, graph, scopes, commits, args.max_merges)
    verify_refs(source, manifest, graph, branches)
    return {**result, 'baseSha': base, 'headSha': reviewed, 'patchDigest': manifest['patchDigest'],
            'excluded': excluded, 'tasks': branches}
