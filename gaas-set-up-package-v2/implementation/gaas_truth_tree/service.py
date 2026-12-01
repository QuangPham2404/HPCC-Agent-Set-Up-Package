"""Supplied records and trusted in-process checkpoint dispatch."""

from dataclasses import dataclass

from .model import (INPUT_KINDS, RECORD_KINDS, STAGES, SUITES, TEST_STATUSES,
                    InvalidInput, aggregate, decode_json, digest, document_path,
                    encode_json, missing_inputs, prerequisites, timestamp)


@dataclass(frozen=True)
class CheckResult:
    """One trusted validator result. Evidence and messages must be sanitized."""

    status: str
    message: str
    evidence: dict | None = None


# Step 2 can populate this code-owned registry. The production CLI has no
# registry configuration, result submission, or validator discovery mechanism.
_VALIDATORS = {}


def _event(timeline, stage, action, kind, data, when, **details):
    checksum = digest(data)
    return {
        "stage": stage, "timestamp": when, "action": action, "kind": kind,
        "path": document_path(stage, kind, len(timeline["history"]) + 1, checksum),
        "sha256": checksum, **details,
    }


def record(project, stage, kind, data):
    if stage not in STAGES or kind not in RECORD_KINDS or (kind == "manifest" and stage != "4"):
        raise InvalidInput("Use a supported stage and record kind. Manifests belong to stage 4.")
    try:
        if kind in INPUT_KINDS:
            value = decode_json(data)
            if not isinstance(value, dict) or not value:
                raise ValueError("Expected nonempty JSON object")
            data = encode_json(value)
        elif not data.decode("utf-8").strip():
            raise ValueError("Empty report")
    except (ValueError, RecursionError) as exc:
        raise InvalidInput("Submit a nonempty UTF-8 report or a nonempty strict JSON object.") from exc
    timeline = project.load()
    stamp = next(stamp for stamp in timeline["stages"] if stamp["stage"] == stage)
    active = stamp["documents"].get(kind)
    if active and active["path"].endswith(f"-{digest(data)}.{RECORD_KINDS[kind][1]}"):
        return timeline
    event = _event(timeline, stage, "record", kind, data, timestamp(), origin=RECORD_KINDS[kind][0])
    return project.append(timeline, event, data)


def _uniform(ids, status, message):
    return {test_id: CheckResult(status, message) for test_id in ids}


def _run_validator(validator, stage, project, timeline):
    ids = SUITES[stage]
    visible = ("0", *prerequisites(stage), stage)
    documents = {event["path"]: event for event in timeline["history"]}
    inputs = {
        stamp["stage"]: {
            kind: decode_json(project.read_document(documents[reference["path"]]))
            for kind, reference in stamp["documents"].items() if kind in INPUT_KINDS
        }
        for stamp in timeline["stages"] if stamp["stage"] in visible
    }
    try:
        results = validator(timeline["project"].copy(), inputs)
        if not isinstance(results, dict) or results.keys() - set(ids):
            raise ValueError("Unexpected test IDs")
        for result in results.values():
            if (not isinstance(result, CheckResult) or result.status not in TEST_STATUSES
                    or not isinstance(result.message, str) or not result.message.strip()
                    or (result.evidence is not None and not isinstance(result.evidence, dict))):
                raise ValueError("Invalid checkpoint result")
            encode_json(result.evidence)
        return {test_id: results.get(test_id, CheckResult("NOT_RUN", "Validator omitted this test."))
                for test_id in ids}
    except Exception:
        # A validator exception can contain private configuration or subprocess output.
        return _uniform(ids, "ERROR", "Validator raised an exception or returned malformed results.")


def checkpoint(project, stage):
    return _checkpoint(project, stage, _VALIDATORS)


def _checkpoint(project, stage, validators):
    """Dispatch only software-registered validators, with an internal test seam."""
    if stage not in SUITES:
        raise InvalidInput("Choose a checkpoint stage. Stage 0 is exploration only.")
    timeline = project.load()
    stamps = {stamp["stage"]: stamp for stamp in timeline["stages"]}
    unmet = [prior for prior in prerequisites(stage) if stamps[prior]["status"] != "PASS"]
    missing = missing_inputs(stamps[stage])
    ids = SUITES[stage]
    if unmet:
        results = _uniform(ids, "BLOCKED", "Required checkpoints must PASS: " + ", ".join(unmet))
    elif missing:
        results = _uniform(ids, "BLOCKED", "Missing supplied records: " + ", ".join(missing))
    elif stage not in validators:
        results = _uniform(ids, "NOT_RUN", "Checkpoint validator is not implemented in Step 1.")
    else:
        results = _run_validator(validators[stage], stage, project, timeline)

    when = timestamp()
    tests = [{"id": test_id, "status": result.status, "message": result.message,
              "timestamp": when}
             for test_id, result in results.items()]
    status = aggregate(tests)
    message = next(test["message"] for test in tests if test["status"] == status)
    if status == "PASS":
        message = ("Configuration complete. Manual verification pending." if stage == "6"
                   else "All required subtests passed.")
    evidence = {test_id: result.evidence for test_id, result in results.items()
                if result.evidence is not None}
    data = encode_json({"project_id": project.project_id, "stage": stage, "status": status,
                        "message": message, "tests": tests, "evidence": evidence})
    event = _event(timeline, stage, "attempt", "validation_results", data, when,
                   status=status, message=message, tests=tests)
    for test in tests:
        if test["id"] in evidence:
            test["evidence_path"] = event["path"]
    return project.append(timeline, event, data)
