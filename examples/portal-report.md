# Release review

Input SHA-256: **c54861ffe96d01ae268c055f1a7b69485396155d8d4d70719284596aa8f79811**
Scope: 1 SARIF run(s), 3 alert(s), 3 reviewed.

The sections reflect the recorded review decisions for this export.

## Fix before release

- **R1-1** · ACCESS-01
  - Source: Example Analyzer, reported level error, db/migrations/001\_documents.sql:18
  - Reason: The supplied policy grants broader access than the agreed document ownership rules.
  - Next step: Narrow the policy and have the application owner review the updated rules.

## Schedule

- **R1-2** · INPUT-02
  - Source: Example Analyzer, reported level warning, app/uploads.py:31
  - Reason: The affected upload route is outside the current rollout.
  - Next step: Assign a developer to review validation before enabling the route.

## Needs evidence

- **R1-3** · COST-01
  - Source: Example Analyzer, reported level warning, app/notifications.py:12
  - Reason: The scan does not include limits applied by the deployment platform.
  - Next step: Ask the deployment owner for the current limits before deciding.
