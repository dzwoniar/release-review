import html
import re

from .inputs import Decision, Scan

SECTIONS = (
    ("block", "Fix before release"),
    ("schedule", "Schedule"),
    ("needs_evidence", "Needs evidence"),
)


def markdown_text(value: str) -> str:
    return re.sub(r"([\\!#*_[\]()~|\x60])", r"\\\1", html.escape(value, quote=False))


def render_report(scan: Scan, decisions: dict[str, Decision]) -> str:
    lines = [
        "# Release review",
        "",
        f"Input SHA-256: **{scan.sha256}**",
        f"Scope: {scan.runs} SARIF run(s), {len(scan.alerts)} alert(s), "
        f"{len(decisions)} reviewed.",
        "",
        "The sections reflect the recorded review decisions for this export.",
        "",
    ]
    if not scan.alerts:
        lines.extend(["No alerts in the supplied export.", ""])

    for status, heading in SECTIONS:
        lines.extend([f"## {heading}", ""])
        start = len(lines)
        for alert in scan.alerts:
            decision = decisions.get(alert.id)
            if (decision.status if decision else "needs_evidence") != status:
                continue
            lines.append(f"- **{alert.id}** · {markdown_text(alert.rule)}")
            lines.append(
                f"  - Source: {markdown_text(alert.tool)}, "
                f"reported level {markdown_text(alert.level)}, "
                f"{markdown_text(alert.location)}"
            )
            if decision:
                lines.append(f"  - Reason: {markdown_text(decision.reason)}")
                lines.append(f"  - Next step: {markdown_text(decision.next_step)}")
            else:
                lines.append("  - Review pending.")
        if len(lines) == start:
            lines.append("None.")
        lines.append("")
    return "\n".join(lines)
