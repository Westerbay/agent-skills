# Verify a GitHub draft PR

Use the GitHub tool to read the created or updated request, or capture a fresh
[`gh pr view`](https://cli.github.com/manual/gh_pr_view) response. Use a private
scratch directory outside the checkout. Select the verified base repository and
the number returned by creation or previously identified for an update.

```bash
gh pr view NUMBER --repo OWNER/REPO --json url,state,isDraft,baseRefName,baseRefOid,headRefName,headRefOid,headRepository,headRepositoryOwner,closingIssuesReferences,labels,assignees,reviewRequests,milestone > observed.json
```

Supply independent expectations from the intended target and authorized changes.
Build the URL from the known host, base repository and PR number. Use the actual
source repository for a fork. Keep the original `collect` context. For example,
this draft should target `main` and include an existing label and requested reviewer.

```json
{
  "url": "https://github.com/app/reader/pull/21",
  "baseRefName": "main",
  "headRepository": "contributor/reader",
  "labels": ["bug"],
  "reviewRequests": ["kai"]
}
```

Save that specification as `expected.json` and run the offline check.

```bash
python3 <draft-pr-skill>/scripts/prepare_pr.py verify --context <context.json> --expected expected.json --observed observed.json
```

The helper checks the URL, open draft state, source repository, both branch names,
and base and head commit IDs. It expects no closing issues unless
`closingIssuesReferences` lists the exact issue URLs authorized or already linked.
Review existing links before editing. Inspect the final body separately for accurate
informational references and unintended closures.

Specify only requested additions as lists of exact label names (`labels`), logins
(`assignees`), reviewer logins or team slugs (`reviewRequests`) and project titles
(`projectItems`, add this field to the query when relevant). Use a title string for
`milestone`. Other existing additions are allowed. Check removals, project identity
and custom fields separately when relevant.

A mismatch exits nonzero. If the base advanced, recheck the diff and its validation.
If permissions, pagination or missing data limit the response, verify through another
available read or report exactly what remains unknown. The helper only compares the
supplied snapshots. It cannot grant permissions or establish their freshness.
