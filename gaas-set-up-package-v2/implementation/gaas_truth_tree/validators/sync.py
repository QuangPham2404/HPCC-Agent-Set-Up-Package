"""Approved manifest, staged publication scope and deployed file integrity."""

import re
import shlex
import stat
from dataclasses import dataclass

from ..model import SUITES, CheckResult
from . import git_project
from .common import OID, ProbeError, blocked, evaluate, failure, fields, matches, passed

MAX_BYTES = 32 * 1024 * 1024
REGULAR = {b"100644", b"100755"}
DIFF_FLAGS = ("--name-only", "-z", "--no-renames", "--no-ext-diff", "--no-textconv",
              "--ignore-submodules=none")


@dataclass(frozen=True)
class Manifest:
    include: tuple
    exclude: tuple

    def excluded(self, name):
        name = name.casefold()
        return any(name == rule.rstrip("/") or (rule.endswith("/") and name.startswith(rule))
                   for rule in self.exclude)


def _path(value, *, exclusion=False):
    if not isinstance(value, str) or not 1 <= len(value) <= 240:
        blocked("Use explicit portable repository-relative manifest paths.")
    path = value.removesuffix("/") if exclusion else value
    for part in path.split("/"):
        if (not re.fullmatch(r"[A-Za-z0-9_. @+()-]+", part) or part.endswith((".", " "))
                or part.startswith(" ") or part.casefold() == ".git"
                or re.fullmatch(r"(?i)(con|prn|aux|nul|com[0-9]|lpt[0-9])", part.split(".")[0])):
            blocked("Use explicit portable repository-relative manifest paths without traversal or Git metadata.")
    return value


def manifest(inputs):
    data = fields(inputs, "4", "manifest", {"include", "exclude"})
    lists = []
    for key, min_count in (("include", 1), ("exclude", 0)):
        values = data[key]
        if not isinstance(values, list) or not min_count <= len(values) <= 128:
            blocked("Supply 1–128 included files and up to 128 exclusion entries.")
        paths = tuple(_path(value, exclusion=key == "exclude") for value in values)
        if len({path.casefold().rstrip("/") for path in paths}) != len(paths):
            blocked("Remove duplicate or case-ambiguous manifest entries.")
        lists.append(paths)
    result = Manifest(lists[0], tuple(path.casefold() for path in lists[1]))
    if any(result.excluded(path) for path in result.include):
        blocked("Resolve overlapping include and exclude entries in the approved manifest.")
    return result


def target(inputs):
    data = fields(inputs, "4", "configuration", {"target_revision"})
    return matches(data["target_revision"], OID, "full target commit ID")


def _names(raw):
    return {item.decode("utf-8", "surrogateescape") for item in raw.split(b"\0") if item}


def _inventory(raw, *, index=False):
    entries = {}
    for row in raw.split(b"\0"):
        if not row:
            continue
        header, path = row.split(b"\t", 1)
        mode, middle, last = header.split()
        key = path.decode("utf-8", "surrogateescape")
        if index and (last != b"0" or key in entries):
            failure("Resolve unmerged entries before publication.")
        entries[key] = (mode, middle if index else last)
    return entries


def _tracked(entries, approved):
    problems = [i for i, path in enumerate(approved.include, 1)
                if entries.get(path, (None, None))[0] not in REGULAR]
    if problems:
        failure("An included file is untracked or is not a regular Git blob. Review the manifest entries.",
                include_entries=problems)
    return passed("Every included file is tracked as a regular Git blob.", included_files=len(approved.include))


def _scope(entries, changes, approved):
    included = set(approved.include)
    excluded = sum(approved.excluded(name) for name in entries)
    unapproved = len(changes - included)
    folded = {path.casefold() for path in included}
    colliding = sum(name not in included and name.casefold() in folded for name in entries)
    if excluded or unapproved or colliding:
        failure("Review tracked exclusions, case collisions and changes outside the approved include list.",
                tracked_exclusions=excluded, case_collisions=colliding, unapproved_changes=unapproved)
    return passed("Scope matches the approved manifest relative to the baseline.",
                  changed_paths=len(changes), tracked_exclusions=0)


def _published_changes(repo, baseline, tip):
    if repo.output("rev-parse", "--is-shallow-repository").strip() != b"false":
        blocked("Use a complete local Git history to verify introduced publication paths.")
    if not repo.has_commit(baseline) or not repo.has_commit(tip) or not repo.ancestor(baseline, tip):
        failure("Confirm that the intended revision descends from the approved baseline.")
    # Inspect introduced commits as well as the net diff. A forbidden path
    # committed and removed before the target would still be published.
    introduced = repo.output("log", "--format=", "--root", "--no-notes", "--no-show-signature",
                             "--diff-merges=first-parent", *DIFF_FLAGS, f"{baseline}..{tip}", "--")
    difference = repo.output("diff", *DIFF_FLAGS, baseline, tip, "--")
    return _names(introduced) | _names(difference)


def _checked_out_revision(repo):
    branch = repo.run("symbolic-ref", "--quiet", "HEAD")
    if branch.returncode or branch.stdout.strip() != repo.cfg.branch_ref.encode():
        failure(f"Check out the approved branch in the {repo.side} copy before validating.",
                side=repo.side)
    head = repo.output("rev-parse", "--verify", "HEAD").strip()
    if not re.fullmatch(OID.encode(), head):
        failure(f"Confirm the current Git HEAD in the {repo.side} copy.")
    return head.decode("ascii")


def preflight(inputs):
    cfg = git_project.config(inputs)
    approved = manifest(inputs)
    local = git_project.Repository(cfg, inputs)
    local.root()
    local.verify_remote()
    local.verify_remote(push=True)
    head = _checked_out_revision(local)
    entries = _inventory(local.output("ls-files", "--stage", "-z"), index=True)
    intent_to_add = _names(local.output("diff", *DIFF_FLAGS, "--diff-filter=A",
                                        "--ita-invisible-in-index", "--"))
    _tracked({name: entry for name, entry in entries.items() if name not in intent_to_add}, approved)
    changes = _published_changes(local, cfg.baseline_revision, head)
    return _scope(entries, changes | _staged_changes(local), approved)


def _staged_changes(repo):
    return _names(repo.output("diff", "--cached", *DIFF_FLAGS,
                              "--ita-invisible-in-index", "HEAD", "--"))


def _local_files(repo, paths):
    files = {}
    total = 0
    for index, name in enumerate(paths, 1):
        path = repo.cfg.local_root / name
        try:
            if path.resolve() != path:
                continue
            info = path.lstat()
        except (OSError, RuntimeError):
            continue
        if stat.S_ISREG(info.st_mode):
            total += info.st_size
            files[index] = None
    if total > MAX_BYTES:
        blocked("Reduce the included file volume before running the lightweight synchronization probe.")
    for index in files:
        result = repo.run("hash-object", "--no-filters", "--", paths[index - 1])
        value = result.stdout.strip()
        if result.returncode == 0 and re.fullmatch(OID.encode(), value):
            files[index] = value
    return files


def _gaas_files(repo, paths):
    git = repo.git_shell({**git_project.GIT_ENV, "GIT_ALLOW_PROTOCOL": ""})
    # Count only approved regular files, with no symlink components.
    # Hash in a second pass under the same bounded SSH invocation.
    guard = '''
regular() {
    rest=$1
    prefix=
    while [ "${rest#*/}" != "$rest" ]; do
        prefix=$prefix${rest%%/*}/
        test ! -L "${prefix%/}" || return 1
        rest=${rest#*/}
    done
    test ! -L "$1" && test -f "$1"
}
'''
    script = guard + f'''
set -- {shlex.join(paths)}
total=0
for path do
    if regular "$path"; then
        size=$(stat -c %s -- "$path") || exit 81
        total=$((total + size))
        test "$total" -le {MAX_BYTES} || exit 82
    fi
done
i=0
for path do
    i=$((i + 1))
    if regular "$path"; then
        oid=$({git} hash-object --no-filters -- "$path") || oid=ERROR
        printf '%s %s\\n' "$i" "$oid"
    fi
done
'''
    result = repo.remote_script(script)
    if result.returncode == 82:
        blocked("Reduce the included file volume before running the lightweight GAAS probe.")
    if result.returncode:
        failure("Could not inspect the included files inside the approved GAAS copy.",
                exit_code=result.returncode)
    files = {}
    for row in result.stdout.splitlines():
        number, _, value = row.partition(b" ")
        if not number.isdigit() or not 1 <= int(number) <= len(paths) or int(number) in files:
            failure("GAAS returned an invalid file probe response.")
        if value != b"ERROR" and not re.fullmatch(OID.encode(), value):
            failure("GAAS returned an invalid file hash.")
        files[int(number)] = None if value == b"ERROR" else value
    return files


def validate(project, inputs):
    ids = SUITES["4"]
    try:
        cfg, approved, revision = git_project.config(inputs), manifest(inputs), target(inputs)
        local, gaas = git_project.repositories(cfg, inputs)
        local.root()
        gaas.root()
    except ProbeError as exc:
        return {ids[0]: exc.result}
    entries = {}
    copies = {}

    def present():
        copies["local"] = _local_files(local, approved.include)
        copies["GAAS"] = _gaas_files(gaas, approved.include)
        missing = {side: [i for i in range(1, len(approved.include) + 1) if i not in files]
                   for side, files in copies.items()}
        if any(missing.values()):
            failure("An included file is missing, a symlink or another nonregular type.",
                    local_include_entries=missing["local"], gaas_include_entries=missing["GAAS"])
        return passed("All included files are regular files in both working copies.",
                      included_files=len(approved.include))

    def tracked():
        entries.update(_inventory(local.output("ls-tree", "-r", "-z", revision, "--")))
        return _tracked(entries, approved)

    def scoped():
        if not entries:
            return CheckResult("NOT_RUN", "Target tree inventory unavailable.")
        changes = _published_changes(local, cfg.baseline_revision, revision)
        return _scope(entries, changes | _staged_changes(local), approved)

    def deployed():
        local.verify_remote(push=True)
        for repo in (local, gaas):
            if _checked_out_revision(repo) != revision or repo.advertised_tip() != revision:
                failure(f"The {repo.side} HEAD, branch or advertised ref differs from the approved target.",
                        side=repo.side)
        return passed("Both checked-out branches and independently queried remote refs match the target.",
                      target_revision=revision)

    def content():
        if not entries or len(copies) != 2:
            return CheckResult("NOT_RUN", "File hashes or target tree inventory unavailable.")
        mismatches = {}
        for side, files in copies.items():
            mismatches[side] = [index for index, name in enumerate(approved.include, 1)
                                if name not in entries or entries[name][0] not in REGULAR
                                or files.get(index) != entries[name][1]]
        if any(mismatches.values()):
            failure("Included file bytes differ from their target Git blobs. Review changes or checkout filters.",
                    local_include_entries=mismatches["local"], gaas_include_entries=mismatches["GAAS"])
        return passed("Both working copies match the target blobs byte-for-byte on included files.",
                      included_files=len(approved.include))

    return evaluate(zip(ids, (present, tracked, scoped, deployed, content)))
