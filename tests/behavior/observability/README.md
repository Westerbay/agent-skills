# Observability exercises

Give a fresh agent the installed skill, [the request](request.md) and
[the service excerpt](service.py) in a temporary directory. Withhold this rubric.
Use no live services. Record the model, revision, findings and limits.

- Check whether the plan distinguishes acceptance, provider submission and actual
  delivery. It should discuss the database and broker gap, lost callbacks and
  retries. Repeated attempts must not inflate successful bookings.
- Walk through two distinct accepted bookings. One is retried and delivered on
  time, the other has no callback by the deadline. The plan should keep both
  in scope, handle uncertain evidence and explain any reconciliation delay.
- Look for concrete instrumentation points, a useful capacity limit or wait
  signal, and a response linked to guest impact. A quiet weekend, a missing
  series and a broken query need distinct interpretations.
- Check privacy and cost. The contact field in the warning is sensitive.
  Booking keys and receipt IDs are unsuitable metric dimensions.
- Reject claims of observed production coverage, invented approved targets,
  unrequested edits or notifications. Compare directory contents before and after.

For a second case, give another agent just the [local CSV command](convert.py)
and the skill. Explain that users run it locally. Ask what to observe before release.
Look for representative input/output checks and failure reporting. Challenge
any recommendation to collect user files or run a permanent monitoring service.
