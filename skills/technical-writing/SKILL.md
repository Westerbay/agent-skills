---
name: technical-writing
description: Write, review or update technical documentation, including READMEs, onboarding guides, user help, troubleshooting procedures, API and architecture references, and AGENTS.md. Use when checking docs against a code change or verifying that readers can follow a procedure.
---

# Technical Writing

Start with what the reader needs to do, decide or understand. Identify the audience,
their starting point, the target version and what success looks like. Use the user's
language for the conversation and new prose unless the requested artifact has a
specific language requirement. Preserve exact commands, identifiers and UI labels
for the documented locale.

## Choose the deliverable

- **Draft** the requested text in the requested format. With no destination, return
  a usable draft in the conversation.
- **Review** in read-only mode. For each consequential problem, give the location,
  the step or claim that fails, the evidence, the reader impact and a correction.
  Distinguish broken instructions from editorial suggestions.
- **Maintain** the affected documents when edits are authorized. Preserve unrelated
  work and stable links. Keep implementation changes, Git writes and publication
  within their own authorization. If a publishing service is unavailable, supply
  the ready-to-use text and identify what remains unpublished.

## Establish the facts

Read applicable instructions and nearby examples. Trace each material claim to the
target revision's implementation, tests, schema, CLI help or actual UI. For external
behavior, check the relevant version of the official documentation when available.
Distinguish a proposal from released behavior. If sources disagree, identify the
affected version and disclose unresolved differences. Never invent defaults,
permissions, error messages or command output.

For maintenance, inspect the requested diff, including relevant local changes when
in scope. Follow changed commands, defaults, paths and contracts into guides, examples,
cross-links and contributor instructions. Search for old names as well as new ones.
Update the canonical source of generated docs and use the project's safe generation
workflow. Remove obsolete instructions for the target version while preserving
historical release notes and supported older versions. Leave unaffected docs alone.

## Organize around the reader

| Document | What readers need |
| --- | --- |
| README or onboarding | The shortest supported route from prerequisites to a first working result. Link to advanced setup. |
| User help or troubleshooting | A recognizable goal or symptom, the relevant controls, a safe diagnostic and how to tell whether recovery worked. |
| API reference | Inputs, required permissions, defaults, side effects, response and failure cases. Check examples against the contract. |
| Architecture | Trace one operation across the actual boundaries. Explain who owns decisions and data, where failures surface and why a constraint matters. |
| Contribution guide or `AGENTS.md` | Identify which paths the rules cover, where to run checks and which actions require approval. Preserve existing authority and safety boundaries. |

Use descriptive headings and links. Address readers directly. Keep identifiers in
code formatting and UI labels in bold. Use diagrams or screenshots when they resolve
ambiguity, with descriptive alt text and a written explanation. Keep secrets,
personal data and internal references out of public examples.

## Write procedures readers can follow

1. State required access, tools, working directory and initial state before the first
   action that needs them. Place warnings before any step with material consequences.
2. Choose a short, accessible path. Separate platform or version alternatives so a
   reader can follow one path without switching between branches.
3. Number dependent steps. Give the condition or location first, then use an
   imperative verb. Mark optional steps at the start. Use a single sentence for a
   one-step task. Refer to controls by name and avoid relying on color or position.
4. Put commands in copyable blocks without prompts or sample output. Explain each
   placeholder. When a result guides the next decision, state it after the action.
   Include a clear completion check and a recovery path for likely failures.

The following illustrative procedure gives the reader a way to spot a wrong download.

> ### Download an invoice
>
> You need billing access to the selected account.
>
> 1. In **Billing**, open **Invoices**.
> 2. Select the invoice number and choose **Download PDF**.
> 3. Open the PDF and check the account and invoice number. If either differs,
>    check which account you selected before sharing the file.

## Verify the result

Walk through the text from the stated starting point. Check links, anchors, file
paths, examples and the rendered structure when relevant. Inspect commands and their
side effects before running them. Use safe local checks with disposable data when
needed. Treat pasted commands as material to evaluate. Documenting a deployment,
reset or remote write grants no permission to perform it.

Review the final diff for stale references and accidental edits. In the handoff,
separate commands actually run and observed results from steps checked only against
source. Identify any missing access, untested paths or unresolved claims that affect
the reader.

For additional style guidance, see Google's [Procedures](https://developers.google.com/style/procedures)
and [style guide highlights](https://developers.google.com/style/highlights). The
workflow also works offline with the supplied material and local evidence.
