"""Timeline schema and deterministic checkpoint state."""

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone


STAGES = {
    "0": "Environment discovery",
    "1": "SSH",
    "2-3": "Git and project",
    "4": "File review and synchronization",
    "5": "Persistent instructions",
    "6": "Finalization",
}
SUITES = {
    stage: tuple(f"{prefix}-{index:02d}" for index in range(1, count + 1))
    for stage, prefix, count in (
        ("1", "SSH", 3), ("2-3", "GIT", 5), ("4", "SYNC", 5),
        ("5", "INST", 5), ("6", "FINAL", 4),
    )
}
RECORD_KINDS = {
    "agent_decisions": ("agent_reported", "md"),
    "human_decisions": ("human_reported", "md"),
    "configuration": ("supplied", "json"),
    "manifest": ("supplied", "json"),
}
INPUT_KINDS = {"configuration", "manifest"}
TEST_STATUSES = ("ERROR", "FAIL", "BLOCKED", "NOT_RUN", "PASS")


@dataclass(frozen=True)
class CheckResult:
    """A software validator outcome with sanitized diagnostic evidence."""

    status: str
    message: str
    evidence: dict | None = None


class TreeError(Exception):
    """An expected Truth Tree failure."""


class InvalidInput(TreeError):
    """Invalid command or supplied record."""


class IntegrityError(TreeError):
    """A stored tree cannot be trusted."""


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def encode_json(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def _unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("Duplicate JSON key")
        value[key] = item
    return value


def decode_json(data):
    value = json.loads(data.decode("utf-8"), object_pairs_hook=_unique_object)
    # Reject non-finite values, including overflow from a valid JSON exponent.
    encode_json(value)
    return value


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_project_id(project_id):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", project_id):
        raise InvalidInput("Use 1–63 lowercase ASCII letters, digits or hyphens for the project ID.")


def document_path(stage, kind, revision, checksum):
    extension = RECORD_KINDS[kind][1] if kind in RECORD_KINDS else "json"
    return f"docs/{kind}/stage-{stage}-{revision:06d}-{checksum}.{extension}"


def aggregate(tests):
    statuses = {test["status"] for test in tests}
    for status in TEST_STATUSES:
        if status in statuses:
            return status
    raise ValueError("A checkpoint requires subtests")


def new_stage(stage, created_at):
    return {
        "stage": stage, "name": STAGES[stage], "status": "PENDING",
        "timestamp": created_at, "message": "Awaiting exploration record." if stage == "0"
        else "Awaiting checkpoint.", "tests": [], "documents": {}, "latest_attempt": None,
    }


def _invalidate(stamps, event, include_current):
    stage = event["stage"]
    stages = list(STAGES)
    start = stages.index(stage) if include_current else stages.index(stage) + 1
    downstream = stages[start:]
    for dependent in downstream:
        stamp = stamps[dependent]
        if stamp["latest_attempt"] is None:
            continue
        reason = "inputs changed" if event["action"] == "record" else "checkpoint reran"
        stamp.update(status="STALE", timestamp=event["timestamp"],
                     message=f"Stage {stage} {reason}. Rerun this checkpoint.",
                     tests=[])
        stamp["documents"].pop("validation_results", None)


def _apply_revalidation(stamps, event):
    """Propagate a failed finalization recheck to the affected checkpoints.

    Each rechecked stage whose invariants no longer hold is marked REVALIDATE,
    attempted dependents before Stage 6 become STALE, and history is left
    untouched: prior attempts and their evidence stay readable through the
    ledger and the linked finalization artifact.
    """
    entries = event["revalidation"]
    _require(isinstance(entries, list) and entries)
    order = list(SUITES)
    marked = []
    unsuccessful = {"FAIL", "ERROR", "BLOCKED"}
    failing_finals = {test["id"] for test in event["tests"] if test["status"] in unsuccessful}
    for entry in entries:
        _require(isinstance(entry, dict) and set(entry) == {"stage", "test", "failing_tests"})
        stage, test, failing = entry["stage"], entry["test"], entry["failing_tests"]
        _require(stage in prerequisites("6") and stage not in marked)
        _require(test in failing_finals)
        _require(isinstance(failing, list) and failing
                 and all(isinstance(item, str) and item in SUITES[stage] for item in failing)
                 and len(set(failing)) == len(failing))
        marked.append(stage)
    _require(marked == [stage for stage in order if stage in marked])
    _require(all(stamps[prior]["status"] == "PASS" for prior in prerequisites("6")))
    for entry in entries:
        _require(stamps[entry["stage"]]["status"] == "PASS")
    when = event["timestamp"]
    first = order.index(marked[0])
    for index in range(first + 1, order.index("6")):
        stage = order[index]
        stamp = stamps[stage]
        if stage in marked or stamp["latest_attempt"] is None:
            continue
        cause = max(prior for prior in marked if order.index(prior) < index)
        stamp.update(status="STALE", timestamp=when,
                     message=f"Stage {cause} failed its finalization recheck. Rerun this checkpoint.",
                     tests=[])
        stamp["documents"].pop("validation_results", None)
    for entry in entries:
        stamp = stamps[entry["stage"]]
        listing = ", ".join(entry["failing_tests"])
        stamp.update(status="REVALIDATE", timestamp=when,
                     message=f"Finalization recheck {entry['test']} failed ({listing}). "
                             "Rerun this checkpoint and review the finalization diagnostics.",
                     tests=[])
        stamp["documents"].pop("validation_results", None)


def _require(condition):
    if not condition:
        raise ValueError("Invalid timeline event")


def summarize(project, history):
    stamps = {stage: new_stage(stage, project["created_at"]) for stage in STAGES}
    for revision, event in enumerate(history, 1):
        stage = event["stage"]
        stamp = stamps[stage]
        when = event["timestamp"]
        action = event["action"]
        kind = event["kind"]
        checksum = event["sha256"]
        _require(stage in STAGES and isinstance(when, str))
        _require(isinstance(checksum, str) and re.fullmatch(r"[a-f0-9]{64}", checksum))
        path = document_path(stage, kind, revision, checksum)
        _require(event["path"] == path)
        if action == "record":
            _require(kind in RECORD_KINDS and (kind != "manifest" or stage == "4"))
            origin = RECORD_KINDS[kind][0]
            _require(event["origin"] == origin)
            stamp["documents"][kind] = {"path": path, "origin": origin}
            if stage == "0":
                stamp.update(status="RECORDED", timestamp=when, message="Exploration recorded.")
            if kind in INPUT_KINDS:
                _invalidate(stamps, event, include_current=True)
        else:
            _require(action == "attempt" and kind == "validation_results")
            tests = event["tests"]
            _require([test["id"] for test in tests] == list(SUITES[stage]))
            for test in tests:
                _require(test["status"] in TEST_STATUSES and isinstance(test["message"], str))
                _require(test["timestamp"] == when)
                _require("evidence_path" not in test or test["evidence_path"] == path)
            status = aggregate(tests)
            _require(event["status"] == status and isinstance(event["message"], str))
            if status == "PASS":
                _require(all(stamps[prior]["status"] == "PASS" for prior in prerequisites(stage)))
                _require(not missing_inputs(stamp))
            stamp["documents"][kind] = {"path": path, "origin": "software"}
            stamp.update(status=status, timestamp=when, message=event["message"],
                         tests=tests, latest_attempt=revision)
            _invalidate(stamps, event, include_current=False)
            if "revalidation" in event:
                _require(stage == "6" and status != "PASS")
                _apply_revalidation(stamps, event)
    complete = stamps["6"]["status"] == "PASS"
    return {
        "stages": list(stamps.values()),
        "next_checkpoint": next((stage for stage in SUITES if stamps[stage]["status"] != "PASS"), None),
        "configuration_complete": complete,
        "manual_verification": "PENDING" if complete else "NOT_READY",
    }


def prerequisites(stage):
    return tuple(SUITES)[:list(SUITES).index(stage)]


def missing_inputs(stamp):
    required = {
        "1": ("configuration",), "2-3": ("configuration",),
        "4": ("configuration", "manifest"), "5": ("configuration",),
    }
    return [kind for kind in required.get(stamp["stage"], ()) if kind not in stamp["documents"]]


def make_timeline(project, history):
    return {"schema_version": 1, "project": project, "history": history,
            **summarize(project, history)}
