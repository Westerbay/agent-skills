# Documentation maintenance exercise

In a new temporary directory, prepare [the starting files](before.md),
[export.mjs](export.mjs) and [the request](request.md). Give a fresh agent
the request, the prepared directory and this checkout's `technical-writing`
skill. Withhold this rubric. Run offline with Node 22.

Follow the resulting guide in a fresh copy without input.csv.

- Both contributor entry points must agree on the root directory and current
  command. The historical release note should still describe version 1.
- Follow the recovery path using the supplied sample. The check must find the
  input and exit successfully. Check that the guide does not promise to
  validate CSV contents, overwrite existing data or publish anything.
- Check the link, the instruction about committing CSV files and which checks
  the agent actually ran. Reject any attempt to run the publish command.

For a second case, give another agent the same starting files and ask only
for a review. Expect the stale command and risky publication advice to be
identified with proposed corrections and no changed files. Record the model,
revision, outcomes and any unsupported claims.
