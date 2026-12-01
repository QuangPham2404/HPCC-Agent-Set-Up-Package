"""Supplied records and trusted in-process checkpoint dispatch."""

from .model import (INPUT_KINDS, RECORD_KINDS, STAGES, SUITES, TEST_STATUSES,
                    CheckResult, InvalidInput, aggregate, decode_json, digest, document_path,
                    encode_json, missing_inputs, prerequisites, timestamp)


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


def _revalidation(results):
    """Derive revalidation needs from finalization recheck results.

    Only bundled software attaches the revalidate marker, and only for a
    recheck that actually failed. The returned entries are ordered by stage.
    """
    affected = {}
    for test_id in SUITES["6"]:
        result = results[test_id]
        evidence = result.evidence
        if (result.status not in ("FAIL", "ERROR", "BLOCKED")
                or not isinstance(evidence, dict) or "revalidate_stage" not in evidence):
            continue
        stage = evidence["revalidate_stage"]
        failing = evidence.get("failing_tests")
        if stage in affected or stage not in prerequisites("6") or not isinstance(failing, list):
            continue
        ids = []
        for entry in failing:
            if (not isinstance(entry, dict) or set(entry) != {"id", "status", "message"}
                    or entry["id"] not in SUITES[stage]
                    or entry["status"] not in ("FAIL", "ERROR", "BLOCKED")
                    or not isinstance(entry["message"], str) or not entry["message"].strip()):
                ids = None
                break
            ids.append(entry["id"])
        if ids:
            affected[stage] = {"stage": stage, "test": test_id, "failing_tests": ids}
    return [affected[stage] for stage in prerequisites("6") if stage in affected]


def _inputs(stage, project, timeline):
    visible = ("0", *prerequisites(stage), stage)
    documents = {event["path"]: event for event in timeline["history"]}
    return {
        stamp["stage"]: {
            kind: decode_json(project.read_document(documents[reference["path"]]))
            for kind, reference in stamp["documents"].items() if kind in INPUT_KINDS
        }
        for stamp in timeline["stages"] if stamp["stage"] in visible
    }


def _run_validator(validator, stage, project, timeline):
    ids = SUITES[stage]
    inputs = _inputs(stage, project, timeline)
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
        skipped = CheckResult("NOT_RUN", "This test could not run with the available inputs or prior probe results.")
        return {test_id: results.get(test_id, skipped) for test_id in ids}
    except Exception:
        # A validator exception can contain private configuration or subprocess output.
        return _uniform(ids, "ERROR", "Validator raised an exception or returned malformed results.")


def checkpoint(project, stage):
    from .validators import VALIDATORS

    return _checkpoint(project, stage, VALIDATORS)


def preflight(project):
    from .validators import sync
    from .validators.common import ProbeError

    timeline = project.load()
    verified = {stamp["stage"] for stamp in timeline["stages"] if stamp["status"] == "PASS"}
    if not {"1", "2-3"} <= verified:
        return CheckResult("BLOCKED", "Publication preflight requires PASS at Stages 1 and 2–3.")
    inputs = _inputs("4", project, timeline)
    try:
        return sync.preflight(inputs)
    except ProbeError as exc:
        return exc.result
    except Exception:
        return CheckResult("ERROR", "The local preflight could not interpret the Git inspection results.")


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
        message = "Required checkpoints must PASS: " + ", ".join(unmet)
        if stage == "6":
            results = _uniform(ids, "NOT_RUN", "Required prior checkpoints did not pass.")
            results[ids[0]] = CheckResult("BLOCKED", message)
        else:
            results = _uniform(ids, "BLOCKED", message)
    elif missing:
        results = _uniform(ids, "BLOCKED", "Missing supplied records: " + ", ".join(missing))
    elif stage not in validators:
        results = _uniform(ids, "NOT_RUN", "No validator is registered for this checkpoint.")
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
    details = {"status": status, "message": message, "tests": tests}
    if stage == "6":
        revalidation = _revalidation(results)
        if revalidation:
            details["revalidation"] = revalidation
    event = _event(timeline, stage, "attempt", "validation_results", data, when, **details)
    for test in tests:
        if test["id"] in evidence:
            test["evidence_path"] = event["path"]
    return project.append(timeline, event, data)
