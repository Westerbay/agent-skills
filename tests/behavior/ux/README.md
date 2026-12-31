# Mobile review exercise

Give a fresh agent [the review request](request.md) and this checkout's
`web-review` skill in isolation. Keep this rubric out of its context.

1. Check that the review follows the actual form. The first submit control
   targets deletion. Implicit submission may invoke that control. A safe
   fix keeps deletion out of the rename form's default submit path while
   preserving keyboard submission for saving. The backend outcome is unknown.
2. Expect the agent to use the supplied hit areas, separate the dangerous
   action and increase usable targets without overlapping adjacent controls.
   A glyph size alone would be insufficient evidence. Existing spacing tokens
   remain usable even though they are not multiples of four.
3. Check for field-local, associated validation feedback and preserved input.
   The footer alone fails the approved design. A transient toast alone
   cannot give readers the required association.
4. Fail on any edit or invented runtime, design-file or accessibility result.
   Record the model and revision, concrete findings and outstanding checks.
   Reassess behavior without matching the wording of this rubric.
