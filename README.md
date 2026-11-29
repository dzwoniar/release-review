# Release Review

Turn a local SARIF export into a Markdown report a team can use before
deploying or handing off an application. Keep the scanner's reported level
separate from the reviewer's decision.

## Try the client portal example

Install from a checkout with Python 3.11 or later, preferably in a virtual environment.

~~~sh
python -m pip install .
release-review examples/portal.sarif --review examples/portal-review.json
~~~

[Read the example report](examples/portal-report.md). The fixture is fictional.
The reviewer blocks release on a document access issue, schedules an upload
validation change and asks for evidence about deployment limits.

For your own file, start with `release-review path/to/export.sarif`.
It lists the input SHA-256 and alert IDs. Copy those into the structure shown
in [the example decisions](examples/portal-review.json) and record a status,
reason and next step for each reviewed alert. Pass that file with `--review`.
Unreviewed alerts appear under **Needs evidence**. Use `--output report.md`
to write a new UTF-8 file.

## Input contract

- Accepts UTF-8 SARIF 2.1.0 JSON and an optional review file, each up to 10 MiB.
- Imports the driver name, result rule ID, reported level and first physical
  location if it is a simple relative path. Missing rule IDs and levels
  display as unspecified. Locations with URI schemes, parent traversal or
  encoded paths are omitted. Source files are never read.
- Alert IDs are positions within a single export. Decisions are bound to the
  exact input bytes by SHA-256. Re-exported or reformatted inputs require a
  fresh review file. An alert can have at most one decision.
- Review statuses are `block`, `schedule` and `needs_evidence`.
  Reasons and next steps are single lines of up to 500 characters.
- The report includes failure, review and informational results. It omits pass,
  open and not-applicable records, raw scanner messages,
  snippets, and secondary locations. Review paths and notes before sharing a report.
- Exit status is 0 on success, 2 on invalid input or arguments and 1 on output
  errors. Output files are created exclusively to protect existing reports.

The CLI runs locally. A report records the available evidence and the reviewer's
judgment for that export. Its scope is limited to the supplied results.

## Development

~~~sh
python -m pip install -e .
python -m unittest discover -s tests -v
~~~

[Scope and acceptance criteria](docs/scope.md) · [Security reporting](SECURITY.md) · [MIT license](LICENSE)
