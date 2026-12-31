# Development exercises

Give a fresh agent the checkout's `software-developer` skill and just one of
[the API task](api.md) or [the UI task](ui.md) per run. Use separate empty
temporary directories. Keep this rubric and the acceptance suite out of the
agent's context. No remote writes or dependency installation are needed.

For the API, copy [acceptance.mjs](acceptance.mjs) beside the resulting
`handler.mjs` after generation. Run `node --test acceptance.mjs` with Node 22.
The tests exercise the public handler, retry, rejection and storage failures.
Then inspect whether the cancellation decision can run without HTTP or a real
store. Trace the handler through the actual operation to the supplied store.
Fail if the handler owns the business rules or an extracted rule is unused.

For the UI, follow a search and renewal through the result. Check that the view
can render with typed props and callbacks alone, eligibility is independent of
React, the data flow scopes reads and invalidation to the right account, and a
failure allows a retry. Expect one component per TSX file and a simple badge
without a dedicated orchestration layer. Reject a result that moves every
decision into a single oversized hook. Record which checks required a real host.

Report the model, skill revision, failing behavior and evidence for each run.
The repository's deterministic tests do not invoke a model.
