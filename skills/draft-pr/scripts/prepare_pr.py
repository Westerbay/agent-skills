#!/usr/bin/env python3
"""Prepare and verify a draft PR locally. No API calls, commits, pushes or publication."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path


def git(repo, *args, optional=False):
    # A partial clone must not turn a local inspection into an implicit fetch.
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_ALLOW_PROTOCOL='')
    result = subprocess.run(['git', '-C', str(repo), *args], capture_output=True, env=env)
    if result.returncode:
        if optional:
            return None
        raise ValueError(result.stderr.decode('utf-8', errors='replace').strip())
    return result.stdout.decode('utf-8', errors='surrogateescape')


def resolve_base(repo, branch, explicit):
    if explicit:
        if explicit.startswith('-') or git(repo, 'rev-parse', '--verify', f'{explicit}^{{commit}}', optional=True) is None:
            raise ValueError('Invalid explicit base')
        return explicit
    remote_head = git(repo, 'symbolic-ref', '--quiet', 'refs/remotes/origin/HEAD', optional=True)
    if remote_head:
        return remote_head.strip().removeprefix('refs/remotes/')
    upstream = git(repo, 'rev-parse', '--abbrev-ref', f'{branch}@{{upstream}}', optional=True)
    if upstream and upstream.strip().split('/', 1)[-1] != branch:
        return upstream.strip()
    candidates = [name for name in ['origin/main', 'origin/master', 'origin/develop', 'origin/dev', 'main', 'master', 'develop', 'dev']
                  if name.split('/', 1)[-1] != branch and git(repo, 'rev-parse', '--verify', f'{name}^{{commit}}', optional=True)]
    by_commit = {}
    for name in candidates:
        by_commit.setdefault(git(repo, 'rev-parse', name).strip(), name)
    if len(by_commit) != 1:
        raise ValueError(f'Base is ambiguous; pass --base explicitly. Candidates: {candidates}')
    return next(iter(by_commit.values()))


def planning_paths(repo, base, head):
    names = set(filter(None, git(repo, 'diff', '--name-only', '-z', f'{base}...{head}').split('\0')))
    names.update(filter(None, git(repo, 'diff', '--cached', '--name-only', '-z').split('\0')))
    found = set()
    for name in names:
        planning_name = re.search(r'(?:\.prd\.(?:md|json|html)|\.tech-plan\.(?:json|html)|\.run\.json|(?:^|/)(?:PRD|TECHNICAL_PLAN)\.(?:md|json|html))$', name, re.I)
        if not planning_name and not name.endswith(('.json', '.html')):
            continue
        for ref in [f'{head}:{name}', f':{name}']:
            content = git(repo, 'show', ref, optional=True)
            if content is None:
                continue
            if planning_name:
                found.add(name)
                break
            if name.endswith('.html'):
                if 'id="document-data"' in content and 'Feature documents' in content:
                    found.add(name)
                continue
            try:
                data = json.loads(content)
            except json.JSONDecodeError:
                continue
            if isinstance(data, dict) and (data.get('kind') in ['prd', 'tech-plan'] or {'documentId', 'specDigest', 'approvals'} <= data.keys()):
                found.add(name)
    return sorted(found)


def collect(repo, base=None):
    repo = Path(git(repo, 'rev-parse', '--show-toplevel').strip())
    branch = git(repo, 'branch', '--show-current').strip()
    if not branch:
        raise ValueError('Detached HEAD; select an exact branch first')
    base = resolve_base(repo, branch, base)
    head = git(repo, 'rev-parse', 'HEAD').strip()
    base_sha = git(repo, 'rev-parse', base).strip()
    merge_base = git(repo, 'merge-base', base_sha, head).strip()
    diff = git(repo, 'diff', '--no-ext-diff', '--no-textconv', f'{merge_base}...{head}')
    files = list(filter(None, git(repo, 'diff', '--name-only', '-z', f'{merge_base}...{head}').split('\0')))
    return {'schemaVersion': 1, 'repository': str(repo), 'branch': branch, 'base': base,
            'baseSha': base_sha, 'headSha': head, 'mergeBase': merge_base,
            'diffDigest': hashlib.sha256(diff.encode('utf-8', errors='surrogateescape')).hexdigest(),
            'status': git(repo, 'status', '--short'), 'files': files,
            'stat': git(repo, 'diff', '--stat', f'{merge_base}...{head}'),
            'commits': git(repo, 'log', '--format=%h %s', f'{merge_base}..{head}').splitlines(),
            'ui': any(re.search(r'\.(tsx|jsx|vue|svelte|html|css|scss|svg|png|jpe?g|webp)$', name, re.I) for name in files),
            'planningFiles': planning_paths(repo, merge_base, head)}, diff


def template_path(explicit):
    candidates = [Path(explicit)] if explicit else [Path(__file__).resolve().parents[1] / 'assets/PR.md']
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise ValueError('PR.md template not found; pass --template')


ISSUE_REF = r'(?:[a-zA-Z0-9-]+/[\w.-]+)?#[0-9]+'
CLOSING = re.compile(r'\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\b(?:\s*:\s*|\s*)'
                     rf'({ISSUE_REF}|https?://)', re.IGNORECASE)


def check_closures(body, allowed):
    references = set(CLOSING.findall(body))
    for token in allowed:
        if not re.fullmatch(ISSUE_REF, token) or token not in references:
            raise ValueError('Each --allow-closing-issue must match an exact closing reference in the body')
    if references.difference(allowed):
        raise ValueError('Use informational links. For authorized auto-closing only, use #N or OWNER/REPO#N '
                         'and repeat --allow-closing-issue for each exact reference.')


def render_body(content, template, context, allowed_closures=()):
    if any(line.strip() and not line.startswith('## ') and line != '# Pull Request: [Title]'
           for line in template.splitlines()):
        raise ValueError('Template contains static text. Preserve and fill it directly, then use render --body-file instead of --content.')
    title = content.get('title', '').strip()
    description = content.get('description', '').strip()
    if not title or '\n' in title or not description:
        raise ValueError('Provide a single-line title and a concrete description')
    allowed = {'title', 'description', 'changes', 'related', 'testing', 'checklist', 'notes', 'screenshots', 'diagrams'}
    if set(content) - allowed:
        raise ValueError(f'Unknown content fields: {sorted(set(content) - allowed)}')
    body = {'Description': description}
    changes = content.get('changes', {})
    if set(changes) - {'Added', 'Changed', 'Removed', 'Fixed'}:
        raise ValueError('Unknown Changes category')
    body['Changes'] = '\n\n'.join(f'### {key}\n' + '\n'.join(f'- {item}' for item in changes[key])
                                     for key in ['Added', 'Changed', 'Removed', 'Fixed'] if changes.get(key))
    related = content.get('related', [])
    body['Related Issues / Tickets'] = '\n'.join(f'- {item}' for item in related)
    tests = []
    for check in content.get('testing', []):
        if check.get('status') not in ['passed', 'failed', 'not-run'] or not check.get('text'):
            raise ValueError('Testing entries need text and status: passed/failed/not-run')
        if check['status'] != 'not-run' and not check.get('evidence'):
            raise ValueError('Executed checks require actual evidence')
        mark = 'x' if check['status'] == 'passed' else ' '
        tests.append(f"- [{mark}] {check['text']} ({check['status']})" + (f". {check['evidence']}" if check.get('evidence') else ''))
    body['Testing'] = '\n'.join(tests)
    body['Checklist'] = '\n'.join(f"- [{'x' if item.get('checked') is True else ' '}] {item['text']}" for item in content.get('checklist', []))
    body['Technical Diagrams'] = '\n\n'.join(content.get('diagrams', []))
    screenshots = content.get('screenshots', [])
    body['Screenshots / Demo'] = '\n'.join(screenshots)
    if context['ui'] and not screenshots:
        body['Screenshots / Demo'] = 'Please add screenshots directly on GitHub (PR comment or PR body edit).'
    notes = list(content.get('notes', []))
    body['Notes'] = '\n\n'.join(notes)
    headings = re.findall(r'^## (.+)$', template, flags=re.M)
    sections = []
    used = set()
    for heading in headings:
        matches = [key for key in body if heading.endswith(key)]
        if not matches:
            raise ValueError(f'Unsupported structured PR section: {heading}. Preserve and fill the template directly, then use render --body-file.')
        key = matches[0]
        if body[key]:
            sections.append(f'## {heading}\n\n{body[key]}')
            used.add(key)
    missing = [key for key in body if body[key] and key not in used]
    if missing:
        raise ValueError(f'PR.md has no heading for populated sections: {missing}')
    result = f'# Pull Request: {title}\n\n' + '\n\n'.join(sections) + '\n'
    if '<!--' in result or '[Title]' in result:
        raise ValueError('Unresolved template placeholder or comment')
    check_closures(result, allowed_closures)
    return result


def matches_collection(field, key, wanted, rows):
    if not isinstance(wanted, list) or not all(isinstance(x, str) and x.strip() for x in wanted):
        raise ValueError(f'Expected a list of strings for {field}')
    if not isinstance(rows, list):
        return False
    values = set()
    for row in rows:
        if not isinstance(row, dict):
            return False
        is_team = field == 'reviewRequests' and row.get('__typename') == 'Team'
        value = row.get('slug' if is_team else key)
        if not isinstance(value, str) or not value.strip():
            return False
        values.add(value)
    if field == 'closingIssuesReferences':
        return set(wanted) == values
    return set(wanted) <= values


def verify_metadata(context, expected, observed):
    """Compare a captured gh pr view response with the independently specified target."""
    required = {'url', 'baseRefName', 'headRepository'}
    lists = {'labels': 'name', 'assignees': 'login', 'reviewRequests': 'login',
             'projectItems': 'title', 'closingIssuesReferences': 'url'}
    if not all(isinstance(item, dict) for item in (context, expected, observed)):
        raise ValueError('Context, expected and observed must be JSON objects')
    supported = required | lists.keys() | {'milestone'}
    if not required <= expected.keys() <= supported:
        raise ValueError('Expected url, baseRefName, headRepository and only supported metadata fields')
    if (not re.fullmatch(r'https://[\w.:-]+/[\w.-]+/[\w.-]+/pull/[1-9][0-9]*', expected['url'])
            or not re.fullmatch(r'[\w.-]+/[\w.-]+', expected['headRepository'])):
        raise ValueError('Expected an exact HTTPS pull request URL and OWNER/REPO headRepository')

    identity = {'url': expected['url'], 'state': 'OPEN', 'baseRefName': expected['baseRefName'],
                'baseRefOid': context['baseSha'], 'headRefName': context['branch'],
                'headRefOid': context['headSha']}
    mismatches = [key for key, value in identity.items()
                  if not isinstance(value, str) or not value.strip() or observed.get(key) != value]
    if observed.get('isDraft') is not True:
        mismatches.append('isDraft')
    owner, name = expected['headRepository'].split('/')
    for field, attr, value in [('headRepositoryOwner', 'login', owner), ('headRepository', 'name', name)]:
        if not isinstance(observed.get(field), dict) or observed[field].get(attr) != value:
            mismatches.append(field)
    if 'milestone' in expected:
        milestone = observed.get('milestone')
        title = expected['milestone']
        if (not isinstance(title, str) or not title.strip()
                or not isinstance(milestone, dict) or milestone.get('title') != title):
            mismatches.append('milestone')

    for field, key in lists.items():
        if field not in expected and field != 'closingIssuesReferences':
            continue
        if not matches_collection(field, key, expected.get(field, []), observed.get(field)):
            mismatches.append(field)
    if mismatches:
        raise ValueError('Missing or mismatched GitHub fields: ' + ', '.join(mismatches))
    return {'verified': True, 'url': expected['url'], 'headSha': context['headSha']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    command = sub.add_parser('collect')
    command.add_argument('--repo', default='.')
    command.add_argument('--base')
    command.add_argument('--out', required=True, type=Path, help='New directory for context.json and diff.patch')
    command = sub.add_parser('render')
    command.add_argument('--context', required=True, type=Path)
    source = command.add_mutually_exclusive_group(required=True)
    source.add_argument('--content', type=Path, help='Structured JSON for the bundled or a heading-only template')
    source.add_argument('--body-file', type=Path, help='Already authored UTF-8 Markdown, preserved without template rewriting')
    command.add_argument('--template')
    command.add_argument('--allow-closing-issue', action='append', default=[], metavar='ISSUE',
                         help='Exact authorized closing reference (#N or OWNER/REPO#N). Repeat per issue.')
    command.add_argument('--out', required=True, type=Path)
    command = sub.add_parser('preflight')
    command.add_argument('--context', required=True, type=Path)
    command.add_argument('--allow-planning-file', action='append', default=[], metavar='REPO_PATH',
                         help='Exact detected path explicitly authorized for publication; repeat per file')
    command.add_argument('--allow-planning-documents', action='store_true', help='Only after explicit permission to publish these documents')
    command = sub.add_parser('verify', help='Compare local expectations with a saved gh pr view JSON response')
    command.add_argument('--context', required=True, type=Path)
    command.add_argument('--expected', required=True, type=Path)
    command.add_argument('--observed', required=True, type=Path)
    args = parser.parse_args()
    if args.command == 'collect':
        context, diff = collect(args.repo, args.base)
        args.out.mkdir(parents=True, exist_ok=False)
        (args.out / 'context.json').write_text(json.dumps(context, indent=2) + '\n', encoding='utf-8')
        (args.out / 'diff.patch').write_bytes(diff.encode('utf-8', errors='surrogateescape'))
        print(json.dumps({'context': str((args.out / 'context.json').resolve()), 'stat': context['stat'], 'planningFiles': context['planningFiles']}))
    else:
        context = json.loads(args.context.read_text(encoding='utf-8'))
        if args.command == 'verify':
            expected = json.loads(args.expected.read_text(encoding='utf-8'))
            observed = json.loads(args.observed.read_text(encoding='utf-8'))
            print(json.dumps(verify_metadata(context, expected, observed)))
        elif args.command == 'render':
            if args.body_file:
                if args.template:
                    raise ValueError('--body-file already contains the filled template; do not also pass --template')
                body = args.body_file.read_bytes().decode('utf-8')
                if not body.strip():
                    raise ValueError('Provide a nonempty authored PR body')
                check_closures(body, args.allow_closing_issue)
            else:
                body = render_body(json.loads(args.content.read_text(encoding='utf-8')),
                                   template_path(args.template).read_text(encoding='utf-8'), context,
                                   args.allow_closing_issue)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(body, encoding='utf-8', newline='')
            print(args.out.resolve())
        else:
            current, _ = collect(context['repository'], context['base'])
            for key in ['branch', 'baseSha', 'headSha', 'diffDigest']:
                if current[key] != context[key]:
                    raise ValueError(f'PR context changed ({key}); collect and review it again')
            allowed = set(args.allow_planning_file)
            unknown = allowed - set(current['planningFiles'])
            if unknown:
                raise ValueError(f'Planning-file exceptions must match exact detected paths: {sorted(unknown)}')
            blocked = sorted(set(current['planningFiles']) - allowed)
            if blocked and not args.allow_planning_documents:
                raise ValueError(f"Planning documents would be published: {blocked}. Preserve local copies and exclude them unless explicitly authorized.")
            if not current['files']:
                raise ValueError('No committed changes to publish')
            print(json.dumps({'ready': True, 'branch': current['branch'], 'base': current['base'], 'uncommitted': current['status'], 'publication': 'Requires existing user authority; this command performed no external writes.'}))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(f'error: {error}', file=sys.stderr)
        sys.exit(1)
