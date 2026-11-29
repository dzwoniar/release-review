import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

MAX_INPUT_BYTES = 10 * 1024 * 1024


class InputError(ValueError):
    """A file could not be interpreted as supported input."""


@dataclass(frozen=True)
class Alert:
    id: str
    tool: str
    rule: str
    level: str
    location: str


@dataclass(frozen=True)
class Scan:
    sha256: str
    runs: int
    alerts: list[Alert]


@dataclass(frozen=True)
class Decision:
    status: str
    reason: str
    next_step: str


def read_json(path: Path) -> tuple[dict, str]:
    try:
        with path.open("rb") as source:
            data = source.read(MAX_INPUT_BYTES + 1)
    except OSError as error:
        raise InputError(f"cannot read {path.name}: {error.strerror}") from error
    if len(data) > MAX_INPUT_BYTES:
        raise InputError(f"{path.name} exceeds 10 MiB")
    try:
        value = json.loads(data.decode("utf-8-sig"))
    except json.JSONDecodeError as error:
        raise InputError(
            f"{path.name}: invalid JSON at line {error.lineno}, column {error.colno}"
        ) from error
    except (UnicodeError, RecursionError, ValueError) as error:
        raise InputError(f"{path.name}: cannot parse UTF-8 JSON") from error
    return object_at(value, path.name), hashlib.sha256(data).hexdigest()


def object_at(value: object, field: str) -> dict:
    if not isinstance(value, dict):
        raise InputError(f"{field} must be an object")
    return value


def array_at(value: object, field: str) -> list:
    if not isinstance(value, list):
        raise InputError(f"{field} must be an array")
    return value


def label_at(value: object, field: str, limit: int = 200) -> str:
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value) > limit
        or not value.isprintable()
    ):
        raise InputError(f"{field} must be printable text up to {limit} characters")
    return value.strip()


def first_location(result: dict, field: str) -> str:
    locations = array_at(result.get("locations", []), f"{field}.locations")
    if not locations:
        return "Not provided"
    location = object_at(locations[0], f"{field}.locations[0]")
    physical = object_at(location.get("physicalLocation", {}), f"{field}.physicalLocation")
    artifact = object_at(physical.get("artifactLocation", {}), f"{field}.artifactLocation")
    uri = artifact.get("uri")
    # A scanner location is a label. It is never opened or resolved.
    if (
        not isinstance(uri, str)
        or not re.fullmatch(r"[\w ./-]{1,300}", uri)
        or uri.startswith("/")
        or any(part in {"", ".", ".."} for part in uri.split("/"))
    ):
        return "No supported relative location"
    region = object_at(physical.get("region", {}), f"{field}.region")
    line = region.get("startLine")
    if type(line) is int and 0 < line <= 2_147_483_647:
        return f"{uri}:{line}"
    return uri


def read_scan(path: Path) -> Scan:
    document, digest = read_json(path)
    if document.get("version") != "2.1.0":
        raise InputError("expected SARIF version 2.1.0")
    runs = array_at(document.get("runs"), "runs")
    alerts = []
    for run_number, raw_run in enumerate(runs, start=1):
        run_field = f"run {run_number}"
        run = object_at(raw_run, run_field)
        tool = object_at(run.get("tool"), f"{run_field}.tool")
        driver = object_at(tool.get("driver"), f"{run_field}.tool.driver")
        name = label_at(driver.get("name"), f"{run_field}.tool.driver.name")
        for result_number, raw_result in enumerate(
            array_at(run.get("results", []), f"{run_field}.results"), start=1
        ):
            alert_id = f"R{run_number}-{result_number}"
            result = object_at(raw_result, alert_id)
            kind = result.get("kind", "fail")
            if kind in ("pass", "open", "notApplicable"):
                continue
            if kind not in ("fail", "review", "informational"):
                raise InputError(f"{alert_id}.kind is unsupported")
            rule = label_at(result.get("ruleId", "Unspecified"), f"{alert_id}.ruleId")
            level = result.get("level", "Unspecified")
            if level not in ("none", "note", "warning", "error", "Unspecified"):
                raise InputError(f"{alert_id}.level is unsupported")
            alerts.append(Alert(alert_id, name, rule, level, first_location(result, alert_id)))
    return Scan(digest, len(runs), alerts)


def read_review(path: Path, scan: Scan) -> dict[str, Decision]:
    document, _ = read_json(path)
    if document.get("input_sha256") != scan.sha256:
        raise InputError("review input_sha256 does not match this SARIF export")
    valid_ids = {alert.id for alert in scan.alerts}
    decisions = {}
    for index, raw_decision in enumerate(array_at(document.get("decisions"), "decisions")):
        field = f"decisions[{index}]"
        item = object_at(raw_decision, field)
        alert_id = item.get("id")
        if not isinstance(alert_id, str) or alert_id not in valid_ids:
            raise InputError(f"{field}.id must reference an alert in the export")
        if alert_id in decisions:
            raise InputError(f"duplicate review decision for {alert_id}")
        status = item.get("status")
        if status not in ("block", "schedule", "needs_evidence"):
            raise InputError(f"{field}.status must be block, schedule or needs_evidence")
        reason = label_at(item.get("reason"), f"{field}.reason", limit=500)
        next_step = label_at(item.get("next_step"), f"{field}.next_step", limit=500)
        decisions[alert_id] = Decision(status, reason, next_step)
    return decisions
