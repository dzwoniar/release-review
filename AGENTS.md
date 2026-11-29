# Working on Release Review

- State assumptions and acceptance criteria before implementation.
- Choose the smallest correct design. Add an abstraction when a second use justifies it.
- Keep each change tied to its issue and leave unrelated code alone.
- Verify the documented CLI path. Add a regression for each defect fixed, and report the commands actually run.
- Keep scan data local. Use synthetic fixtures in commits, CI and public issues.
