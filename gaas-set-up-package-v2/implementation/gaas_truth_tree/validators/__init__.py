"""Production checkpoint registry. Only bundled software can supply outcomes."""

from ..model import SUITES, CheckResult, aggregate
from . import git_project, instructions, ssh, sync
from .common import passed


def _recheck(stage, outcomes, success, correction):
    statuses = {test: outcomes[test].status if test in outcomes else "NOT_RUN"
                for test in SUITES[stage]}
    state = aggregate({"status": value} for value in statuses.values())
    return CheckResult(state, success if state == "PASS" else correction, {"subtests": statuses})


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
            synchronization = _recheck("4", sync.validate(project, inputs),
                                        "Approved Git and synchronization outcomes still pass.",
                                        "Synchronization rechecks did not pass. Resolve Stage 4 before finalizing.")
            outcomes["FINAL-03"] = CheckResult(
                synchronization.status, synchronization.message,
                {"git": out_git.evidence["subtests"], "sync": synchronization.evidence["subtests"]},
            )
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
