"""Static linting of the installed project-local operational policy."""

import os
import re
import stat
import sys
from urllib.parse import quote

from ..model import SUITES, CheckResult, decode_json
from . import git_project, ssh, sync
from .common import ProbeError, blocked, evaluate, failure, fields, local_path, passed

POLICY_START = "<!-- GAAS POLICY BEGIN -->"
POLICY_END = "<!-- GAAS POLICY END -->"
MANUAL_READ = "<!-- GAAS DISCOVERY: MANUAL READ BEFORE GAAS WORK -->"
POLICY = """Do all agent and editor work on the local computer. Do not launch an agent or editor server on the GAAS login node.
Use SSH for approved remote operations. Keep login-node operations lightweight and submit all builds, runs and experiments through PBS.
Work only within the researcher's approved GAAS path scopes and respect each read-only or read-write permission.
Keep credentials, private keys, passwords and MFA codes out of project files, cluster configuration records and logs. The researcher handles authentication and host-key approval.
Use the approved shared Git repository. Review the file scope and staged paths, and obtain researcher authorization before publication or significant changes.
Update the GAAS copy by fast-forward only. Stop on divergence and preserve existing files, work and research data."""
FILE_NAME = "gaas_agent_instructions.md"
MAX_DOCUMENT = 256 * 1024


def _regular_text(path, root):
    try:
        if not path.is_relative_to(root) or path.resolve() != path:
            failure("Use an approved project-local regular file with no symlink components.")
        if not stat.S_ISREG(path.lstat().st_mode):
            failure("Use an approved project-local regular file.")
        with path.open("rb") as stream:
            data = stream.read(MAX_DOCUMENT + 1)
    except (OSError, RuntimeError):
        failure("The approved local file is missing or unreadable.")
    if len(data) > MAX_DOCUMENT:
        failure("The local instruction or discovery file exceeds the supported size.")
    try:
        return data.decode("utf-8").splitlines()
    except UnicodeDecodeError:
        failure("Save the local instruction or discovery file as UTF-8.")


def _visible(lines):
    """Yield top-level lines, with an opening fence represented by its line."""
    fence = None
    for index, line in enumerate(lines):
        match = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence:
            if (match and match[1][0] == fence[0] and len(match[1]) >= len(fence)
                    and not match[2].strip()):
                fence = None
        else:
            yield index, line
            if match:
                fence = match[1]


def _config_block(lines):
    positions = [index for index, line in _visible(lines) if line == "```gaas-config"]
    if len(positions) != 1:
        failure("Provide one top-level gaas-config fenced JSON block.")
    start = positions[0]
    close = next((index for index in range(start + 1, len(lines)) if lines[index] == "```"), None)
    if close is None:
        failure("Close the gaas-config fenced JSON block.")
    try:
        values = decode_json("\n".join(lines[start + 1:close]).encode())
    except (ValueError, RecursionError):
        failure("Use strict JSON in the gaas-config block.")
    if not isinstance(values, dict):
        failure("Use a JSON object in the gaas-config block.")
    return values


def _placeholder(value):
    if isinstance(value, str):
        return (not value.strip() or re.search(
            r"<[^>]+>|\$\{[^}]+\}|\{\{[^}]+\}\}|\b(?:TODO|TBD|CHANGEME|CHANGE_ME|REPLACE_ME|YOUR_[A-Z0-9_]+)\b",
            value, re.IGNORECASE) is not None)
    if isinstance(value, list):
        return any(_placeholder(item) for item in value)
    if isinstance(value, dict):
        return any(_placeholder(item) for item in value.values())
    return False


# Optional workload context in the installed file. Never required, never
# matched against checkpoint inputs: the agent fixes execution directories
# and job-script locations during ordinary research, so these values must
# not be able to invalidate onboarding.
CONTEXT_FIELDS = ("pbs_execution_dir", "pbs_job_script")


def expected_configuration(inputs):
    cfg = git_project.config(inputs)
    alias, user, hosts = ssh.config(inputs)
    return {
        "runtime": sys.platform,
        "local_root": str(cfg.local_root),
        "ssh_alias": alias, "gaas_username": user, "gaas_hosts": list(hosts),
        "gaas_root": str(cfg.gaas_root), "gaas_paths": cfg.gaas_paths,
        "sync_method": "shared-git", "remote_name": cfg.remote_name,
        "remote_url": cfg.remote_url, "branch_ref": cfg.branch_ref,
        "target_revision": sync.target(inputs),
        "pbs_account": cfg.pbs_account, "pbs_queue": cfg.pbs_queue,
    }


def validate(project, inputs):
    ids = SUITES["5"]
    try:
        stage = fields(inputs, "5", "configuration", {"installed_file", "discovery"})
        cfg = git_project.config(inputs)
        path = local_path(stage["installed_file"], "installed instructions path")
        if path.name != FILE_NAME or not path.is_relative_to(cfg.local_root):
            blocked(f"Record the approved project-local {FILE_NAME} path.")
        expected = expected_configuration(inputs)
    except ProbeError as exc:
        return {ids[0]: exc.result}

    try:
        lines = _regular_text(path, cfg.local_root)
    except ProbeError as exc:
        return {ids[0]: exc.result}
    results = {ids[0]: passed("The approved project-local instructions exist and are readable.")}

    parsed = {}

    def complete():
        values = _config_block(lines)
        invalid = [name for name, reference in expected.items()
                   if name not in values or (type(values[name]) is not type(reference)
                   and not (name in ("pbs_account", "pbs_queue")
                            and (values[name] is None or isinstance(values[name], str))))
                   or _placeholder(values[name])]
        invalid += [name for name in CONTEXT_FIELDS if name in values
                    and (not (values[name] is None or isinstance(values[name], str))
                         or _placeholder(values[name]))]
        extra = values.keys() - expected.keys() - set(CONTEXT_FIELDS)
        if invalid or extra or expected.keys() - values.keys():
            failure("Populate the required gaas-config fields and remove placeholders or extra fields.",
                    invalid_fields=invalid, extra_field_count=len(extra))
        parsed.update({name: value for name, value in values.items() if name in expected})
        return passed("The required structured fields are populated and contain no recognized placeholders.",
                      required_fields=len(expected))

    def consistent():
        if not parsed:
            return CheckResult("NOT_RUN", "A complete gaas-config block is needed for comparison.")
        mismatched = [name for name, value in expected.items() if value != parsed[name]]
        if mismatched:
            failure("Align installed configuration with current checkpoint inputs and the local runtime.",
                    fields=mismatched)
        return passed("Installed values match the checkpoint inputs and observed runtime.",
                      matching_fields=len(expected))

    def policy():
        visible = list(_visible(lines))
        starts = [index for index, line in visible if line == POLICY_START]
        ends = [index for index, line in visible if line == POLICY_END]
        if (len(starts) != 1 or len(ends) != 1
                or lines[starts[0] + 1:ends[0]] != POLICY.splitlines()):
            failure("Restore the complete canonical GAAS policy block from the validator contract.")
        return passed("The canonical GAAS policy block is present and unchanged.")

    def discovery():
        spec = stage["discovery"]
        if spec == {"mode": "manual"}:
            if sum(line == MANUAL_READ for _, line in _visible(lines)) != 1:
                failure("Add the documented manual-read marker and manually load the installed file.")
            return passed("The installed file explicitly records manual-read discovery.", mode="manual")
        if isinstance(spec, dict) and spec.keys() == {"mode", "file"} and spec["mode"] == "reference":
            ref = local_path(spec["file"], "approved discovery reference file")
            if ref == path:
                failure("Use a separate approved discovery reference file.")
            ref_lines = _regular_text(ref, cfg.local_root)
            relative = os.path.relpath(path, ref.parent).replace(os.sep, "/")
            link = f"[GAAS instructions]({quote(relative)})"
            if sum(line == link for _, line in _visible(ref_lines)) != 1:
                failure("Add the documented project-local Markdown link to the installed instructions.")
            return passed("The approved discovery file contains the correct local link.", mode="reference")
        blocked("Record the documented manual or Markdown-reference discovery mode.")

    results.update(evaluate(zip(ids[1:], (complete, consistent, policy, discovery))))
    return results
