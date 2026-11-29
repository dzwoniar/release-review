# Release review for a client portal

A small agency is preparing to hand off a document portal. A developer has supplied
scan results. The lead needs to decide which items matter before deployment and
which evidence to request from the team.

The fixture is fictional. Its three alerts cover a document policy, upload
validation and notification limits. A reviewer blocks release on the first,
schedules the second and asks for deployment configuration evidence on the third.

## Acceptance

- Preserve the tool name, rule, reported level and first supported code location.
- Use a distinct identifier for each result in this input. Bind review decisions
  to the exact input bytes.
- Show unreviewed alerts under Needs evidence. Only explicit reviewer decisions
  can place an alert under Fix before release or Schedule.
- Show the input scope and render a stable Markdown report.
- Reject malformed input and review mismatches with a clear CLI error.
