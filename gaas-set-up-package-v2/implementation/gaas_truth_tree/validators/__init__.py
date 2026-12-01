"""Production checkpoint registry. Only bundled software can supply outcomes."""

from ..model import SUITES, CheckResult, aggregate
from . import git_project, instructions, ssh, sync
from .common import passed

UNSUCCESSFUL = ("FAIL", "ERROR", "BLOCKED")


def _recheck(stage, outcomes, success, correction):
    """Re-run a stage suite and report whether its checkpoint still holds.

    An unsuccessful recheck carries the affected stage plus the failing
    subtest diagnostics, so finalization can mark that checkpoint for
    revalidation instead of leaving a misleading current PASS.
    """
    statuses = {test: outcomes[test].status if test in outcomes else "NOT_RUN"
                for test in SUITES[stage]}
    state = aggregate({"status": value} for value in statuses.values())
    if state == "PASS":
        return CheckResult(state, success, {"subtests": statuses})
    if state not in UNSUCCESSFUL:
        # The recheck could not run; the checkpoint is unverified, not refuted.
        return CheckResult(state, correction, {"subtests": statuses})
    failing = [{"id": test, "status": statuses[test], "message": outcomes[test].message}
               for test in SUITES[stage] if statuses[test] in UNSUCCESSFUL]
    evidence = {"subtests": statuses, "revalidate_stage": stage, "failing_tests": failing}
    listing = ", ".join(entry["id"] for entry in failing)
    return CheckResult(state, f"{correction} Failing tests: {listing}.", evidence)


def _combined(git_result, sync_result):
    evidence = {"git": git_result.evidence["subtests"], "sync": sync_result.evidence["subtests"]}
    if sync_result.status in UNSUCCESSFUL:
        evidence["revalidate_stage"] = "4"
        evidence["failing_tests"] = sync_result.evidence["failing_tests"]
    return CheckResult(sync_result.status, sync_result.message, evidence)


def finalize(project, inputs):
    # Dispatch has already checked the current stamps and loaded all evidence
    # through the integrity-validating Project loader.
    outcomes = {"FINAL-01": passed("All four required checkpoint stamps and linked evidence are current.",
                                   verified_stages=["1", "2-3", "4", "5"])}
    session = ssh.validate(project, inputs)
    outcomes["FINAL-02"] = _recheck("1", session, "SSH authentication and identity still pass.",
                                    "SSH rechecks did not pass. Resolve Stage 1 before finalizing.")
    if outcomes["FINAL-02"].status == "PASS":
        out_git = _recheck("2-3", git_project.validate(project, inputs), "Git remains valid.",
                           "Git project rechecks did not pass. Resolve Stage 2–3 before finalizing.")
        if out_git.status == "PASS":
            outcomes["FINAL-03"] = _combined(out_git, _recheck(
                "4", sync.validate(project, inputs),
                "Approved Git and synchronization outcomes still pass.",
                "Synchronization rechecks did not pass. Resolve Stage 4 before finalizing."))
        else:
            outcomes["FINAL-03"] = out_git
    else:
        outcomes["FINAL-03"] = CheckResult("NOT_RUN", "Project rechecks require a verified GAAS connection.")
    outcomes["FINAL-04"] = _recheck("5", instructions.validate(project, inputs),
                                    "Installed configuration, policy and discovery checks still pass.",
                                    "Installed instruction rechecks did not pass. Resolve Stage 5 before finalizing.")
    return outcomes


VALIDATORS = {
    "1": ssh.validate, "2-3": git_project.validate, "4": sync.validate,
    "5": instructions.validate, "6": finalize,
}
