# UX decisions for a user journey

Start with the task, the last interaction and the next likely action. Inspect the
approved design and the product's existing components. For a material design choice,
check relevant public research or primary platform guidance when available and
permitted. Keep private details out of searches. If evidence conflicts with an
approved requirement, explain the impact before changing the contract.

Use the following heuristics where they clarify a real decision. Check the effect
on users in context. A preference alone does not establish a defect.

| Principle | Design decision | How to check it |
| --- | --- | --- |
| Proximity | Keep a label, its field, help and recovery together. Use a larger gap between unrelated groups. | At narrow widths, can the user still tell which field an error belongs to? |
| Similarity | Give controls with the same role consistent affordances and use the design system's variants. | Check that a link looks actionable and static text does not mimic a control. |
| Continuity | Align related content along a stable reading path. Keep source and focus order meaningful when columns collapse. | Scan repeated rows and navigate them with the keyboard after reflow. |
| Von Restorff effect | Reserve emphasis for what matters at the current decision point. | Check which action stands out in each independent task. Avoid multiple competing primary actions within one group. |
| Split attention | Put the information needed to decide near the action. Associate field errors programmatically and preserve input. | Trigger a failed submission. Can the user correct it without remembering a disappearing message? |
| Fitts's law | Give the frequent action a large, accessible target close to the last input. Separate destructive actions from the main path. | Measure the interactive area, including icon buttons. Check pointer travel, keyboard submission and adjacent targets. |
| Hick's law | Organize choices by intent. Reveal advanced settings progressively and make them discoverable. | Try finding a less common option. Keep required decisions visible and never silently choose consent. |

## Spacing and touch

Reuse spacing tokens first. If there is no scale, a small starting set such as
4, 8, 12, 16, 24 and 32 CSS px gives consistent padding, gaps and margins.
Adjust for density, type, wrapping and zoom. For example, try 4 px between a
label and input, 16 px between fields and 24 px between groups. Check the
relationships in the rendered page before standardizing new tokens.

For mobile web controls, use at least 44 × 44 CSS px of usable hit area as this
workflow's default, including for a small glyph. Avoid overlapping targets. This
is a product quality target. WCAG's enhanced criterion has defined exceptions.
Respect the platform's own units and guidance for native controls.

For a single-field rename form, place a wide **Save** just below the field with
a quieter **Cancel** beside it. Keep **Delete** separate and outside the default
submit path. After a name conflict, retain the input, associate the explanation
with the field and let the user retry. Check long translated labels on mobile.

## Design conformance

Compare the same route, state, data, viewport and design revision. Match browser
zoom and fonts where possible. Record meaningful gaps as expected versus observed
behavior, impact and the smallest correction. Check relevant loading, empty, no
matches, error, disabled, permission and success states. Distinguish an unspecified
design state from a runtime failure. Use safe fixtures and redact private data.

A static diff can establish a missing association. A screenshot can show clipping.
Neither establishes working keyboard navigation. State what you actually exercised
and mark inaccessible designs or untested interactions as gaps.

## Further reading

- [Carbon spacing scale](https://www.carbondesignsystem.com/building-blocks/foundations/spacing/overview)
- [WAI grouping controls](https://www.w3.org/WAI/tutorials/forms/grouping/)
- [WAI form notifications](https://www.w3.org/WAI/tutorials/forms/notifications/)
- [WCAG enhanced target size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-enhanced.html)
