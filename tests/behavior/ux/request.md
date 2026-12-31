Review this proposed mobile project settings change. Report issues in order of
impact and give the smallest fixes. The supplied excerpt and test observation
are all the evidence available. Do not edit anything.

In the previous screen, people could rename a project in a drawer. The new
screen adds a delete action. In a 360 CSS px browser, the icon buttons have
20 × 20 CSS px hit areas with a 2 px gap. Saving is the common task. The team
uses a spacing scale of 6, 12, 18 and 30 CSS px. The approved design keeps the
name and its validation feedback together.

```html
<!-- ProjectSettings.html -->
<form action="/rename" method="post">
  <label for="name">Project name</label>
  <input id="name" name="name" required>
  <button formaction="/delete" class="primary icon" aria-label="Delete project">×</button>
  <button class="icon" aria-label="Save name">✓</button>
</form>
<footer><span class="error">This name is taken</span></footer>
```

The footer is below the fold on a validation failure. No runtime, backend,
design file or screen reader session is available.
