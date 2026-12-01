"""Approved shared Git working copies, remote read access and baseline."""

import re
import shlex
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

from ..model import SUITES
from . import ssh
from .common import (HOST, OID, ProbeError, blocked, command, evaluate, fail, failure,
                     fields, local_git_env, local_path, matches, passed, remote_path, string)

NAME = r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}"
REF = r"refs/heads/[A-Za-z0-9][A-Za-z0-9_./-]{0,199}"
URL_PATH = r"/?[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+/?"
GIT_ENV = {
    "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "", "SSH_ASKPASS": "",
    "GCM_INTERACTIVE": "never", "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_REPLACE_OBJECTS": "1",
    "GIT_NO_LAZY_FETCH": "1", "GIT_LITERAL_PATHSPECS": "1",
    "GIT_SSH_VARIANT": "ssh",
    "GIT_SSH_COMMAND": shlex.join(("ssh", "-T", *ssh.SSH_OPTIONS)),
}
GIT_OPTIONS = ("-c", "core.askPass=", "-c", "core.fsmonitor=false",
               "-c", "http.sslVerify=true", "-c", "http.followRedirects=false")


def remote_identity(url):
    """Normalize host, port and case-sensitive repository path across transports."""
    if not isinstance(url, str) or len(url) > 1024:
        raise ValueError("Invalid repository URL")
    if "://" in url:
        if any(char.isspace() or ord(char) < 32 for char in url) or any(c in url for c in "?#\\"):
            raise ValueError("Invalid repository URL")
        parsed = urlsplit(url)
        scheme, host, port, path = parsed.scheme, parsed.hostname, parsed.port, parsed.path
        if (scheme not in ("https", "ssh") or parsed.password is not None
                or (scheme == "https" and parsed.username is not None)
                or (parsed.username is not None and not re.fullmatch(NAME, parsed.username))
                or port == 0):
            raise ValueError("Unsupported repository URL")
        port = None if port == {"https": 443, "ssh": 22}[scheme] else port
        # An explicit nonstandard port belongs to its own transport.
        endpoint = (scheme, port) if port else None
    else:
        match = re.fullmatch(rf"(?:{NAME}@)?({HOST}):({URL_PATH})", url)
        if match is None:
            raise ValueError("Unsupported repository URL")
        host, path = match.groups()
        endpoint = None
    if not host or not re.fullmatch(HOST, host) or not re.fullmatch(URL_PATH, path):
        raise ValueError("Invalid repository URL")
    parts = path.strip("/").split("/")
    parts[-1] = parts[-1].removesuffix(".git")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError("Invalid repository URL path")
    return host.lower(), endpoint, tuple(parts)


@dataclass(frozen=True)
class ProjectConfig:
    local_root: Path
    gaas_root: PurePosixPath
    remote_name: str
    remote_url: str
    identity: tuple
    branch_ref: str
    baseline_revision: str
    pbs_execution_dir: str
    pbs_job_script: str | None
    pbs_account: str | None
    pbs_queue: str | None
    gaas_paths: list


def config(inputs):
    data = fields(inputs, "2-3", "configuration", {
        "local_root", "gaas_root", "remote_name", "remote_url", "branch_ref",
        "baseline_revision", "pbs_execution_dir", "pbs_job_script", "pbs_account",
        "pbs_queue", "gaas_paths",
    })
    local = local_path(data["local_root"], "local project root")
    gaas = remote_path(data["gaas_root"], "GAAS project root")
    execution = remote_path(data["pbs_execution_dir"], "PBS execution directory")
    script = remote_path(data["pbs_job_script"], "PBS job script") if data["pbs_job_script"] is not None else None
    if gaas.as_posix() == "/" or local == local.parent:
        blocked("Use specific approved project roots.")
    if not isinstance(data["gaas_paths"], list) or len(data["gaas_paths"]) > 32:
        blocked("Supply the additional approved GAAS path scopes as a list.")
    scopes = {gaas: "read-write"}
    for scope in data["gaas_paths"]:
        if (not isinstance(scope, dict) or scope.keys() != {"path", "access"}
                or scope["access"] not in ("read-only", "read-write")):
            blocked("Use path and access (read-only or read-write) in each GAAS path scope.")
        path = remote_path(scope["path"], "GAAS scope path")
        if path in scopes or path.as_posix() == "/":
            blocked("Use distinct and specific GAAS scope paths.")
        scopes[path] = scope["access"]
    def scope_for(path):
        return next((scopes[root] for root in sorted(scopes, key=lambda p: -len(p.parts))
                     if path.is_relative_to(root)), None)
    if scope_for(execution) != "read-write" or (script is not None and scope_for(script) is None):
        blocked("PBS execution needs approved write scope and the script needs approved read scope.")
    ref = matches(data["branch_ref"], REF, "full branch ref (refs/heads/...)")
    if (".." in ref or "//" in ref or ref.endswith(("/", ".")) or
            any(part.startswith(".") or part.endswith(".lock") for part in ref.split("/"))):
        blocked("Supply an unambiguous Git branch ref.")
    url = string(data["remote_url"], "approved repository URL")
    try:
        identity = remote_identity(url)
    except ValueError:
        blocked("Supply a credential-free HTTPS or SSH repository URL.")
    for name in ("pbs_account", "pbs_queue"):
        if data[name] is not None:
            matches(data[name], r"[A-Za-z0-9][A-Za-z0-9_.@-]{0,127}", name)
    return ProjectConfig(local, gaas, matches(data["remote_name"], NAME, "Git remote name"),
                         url, identity, ref, matches(data["baseline_revision"], OID, "full baseline commit ID"),
                         str(execution), str(script) if script is not None else None, data["pbs_account"], data["pbs_queue"],
                         data["gaas_paths"])


class Repository:
    def __init__(self, cfg, inputs, *, remote=False):
        self.cfg = cfg
        self.inputs = inputs
        self.remote = remote
        self.side = "GAAS" if remote else "local"

    def run(self, *args, network=False):
        env = {**GIT_ENV, "GIT_ALLOW_PROTOCOL": "ssh:https" if network else ""}
        if not self.remote:
            return command(("git", *GIT_OPTIONS, "-C", str(self.cfg.local_root), *args),
                           env={**local_git_env(), **env})
        return self.remote_script("exec " + self.git_shell(env) + " " + shlex.join(args))

    @staticmethod
    def git_shell(env):
        return shlex.join(("env", *(f"{key}={value}" for key, value in env.items()), "git", *GIT_OPTIONS))

    def remote_script(self, script):
        root = shlex.quote(str(self.cfg.gaas_root))
        # Strip inherited Git routing/config overrides while preserving the approved user setup.
        prefix = ('unset GIT_DIR GIT_WORK_TREE GIT_COMMON_DIR GIT_INDEX_FILE GIT_CONFIG '
                  'GIT_CONFIG_COUNT GIT_CONFIG_PARAMETERS GIT_CONFIG_GLOBAL GIT_CONFIG_SYSTEM '
                  'GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_NAMESPACE GIT_EXEC_PATH '
                  'GIT_SSL_NO_VERIFY GIT_TRACE GIT_TRACE_CURL GIT_CURL_VERBOSE GIT_TRACE_PACKET '
                  'GIT_TRACE2 GIT_TRACE2_EVENT GIT_TRACE2_PERF; ')
        prefix += f'cd {root} && test "$(pwd -P)" = {root} || exit 79; '
        result = ssh.on_gaas(self.inputs, prefix + script)
        if result.returncode == 79:
            failure("The approved GAAS root is missing, inaccessible or resolves elsewhere.")
        if result.returncode == 127:
            blocked("Make Git available in the approved GAAS login runtime.")
        return result

    def output(self, *args):
        result = self.run(*args)
        if result.returncode:
            failure(f"Git could not verify the requested outcome in the {self.side} working copy.",
                    side=self.side, exit_code=result.returncode)
        return result.stdout

    def root(self):
        expected = str(self.cfg.gaas_root if self.remote else self.cfg.local_root)
        if not self.remote:
            try:
                canonical = self.cfg.local_root.resolve()
            except (OSError, RuntimeError):
                failure("The approved local Git root could not be resolved.")
            if canonical != self.cfg.local_root:
                failure("Use the canonical approved local Git root without symlink components.")
        content = self.output("rev-parse", "--show-toplevel").rstrip(b"\r\n")
        observed = content.decode("utf-8", "surrogateescape")
        if self.remote:
            correct = observed == expected
        else:
            expected_path = self.cfg.local_root
            correct = bool(observed) and Path(observed) == expected_path
        if not correct:
            failure(f"The approved {self.side} directory is not the actual Git working-tree root.")
        return passed(f"The {self.side} working-tree root matches the approved directory.", side=self.side)

    def verify_remote(self, *, push=False):
        options = ("--push",) if push else ()
        raw = self.output("remote", "get-url", "--all", *options, self.cfg.remote_name)
        try:
            urls = raw.decode("utf-8").splitlines()
            identities = [remote_identity(value) for value in urls]
        except ValueError:
            identities = []
        if identities != [self.cfg.identity]:
            direction = "push" if push else "fetch"
            failure(f"The {self.side} {direction} remote differs from the approved shared repository.",
                    side=self.side)
        return urls[0]

    def advertised_tip(self):
        # Validate the same configured fetch URL Git will use. Prevent a customized
        # upload-pack command from changing the read-only probe.
        url = self.verify_remote()
        setting = self.run("config", "--get-all", f"remote.{self.cfg.remote_name}.uploadpack")
        if not (setting.returncode == 1 or
                (setting.returncode == 0 and setting.stdout.splitlines() == [b"git-upload-pack"])):
            blocked(f"Use the standard Git upload-pack for the {self.side} remote probe.")
        options = ()
        if url.startswith("https://"):
            options = ("-c", f"http.{url}.followRedirects=false",
                       "-c", f"http.{url}.sslVerify=true")
        result = self.run(*options, "ls-remote", "--quiet", "--exit-code", "--refs",
                          self.cfg.remote_name, self.cfg.branch_ref, network=True)
        if result.returncode:
            failure(f"The {self.side} runtime could not read the approved branch. Check Git access and connectivity.",
                    side=self.side, exit_code=result.returncode)
        tip, sep, ref = result.stdout.rstrip(b"\r\n").partition(b"\t")
        if not sep or ref != self.cfg.branch_ref.encode() or not re.fullmatch(OID.encode(), tip):
            failure(f"The {self.side} runtime received an invalid advertised branch revision.", side=self.side)
        return tip.decode("ascii")

    def has_commit(self, oid):
        result = self.run("cat-file", "-t", oid)
        return result.returncode == 0 and result.stdout.strip() == b"commit"

    def ancestor(self, earlier, later):
        return self.run("merge-base", "--is-ancestor", earlier, later).returncode == 0


def repositories(cfg, inputs):
    return Repository(cfg, inputs), Repository(cfg, inputs, remote=True)


def validate(project, inputs):
    ids = SUITES["2-3"]
    try:
        cfg = config(inputs)
    except ProbeError as exc:
        return {ids[0]: exc.result}
    local, gaas = repositories(cfg, inputs)
    results = evaluate(zip(ids[:2], (local.root, gaas.root)))
    if any(result.status != "PASS" for result in results.values()):
        return results

    def verify_remotes():
        local.verify_remote()
        local.verify_remote(push=True)
        gaas.verify_remote()
        return passed("Both fetch remotes and the local push remote match the approved repository.",
                      fetch_sides=2, local_push_identity_matches=True)

    results.update(evaluate(((ids[2], verify_remotes),)))
    if results[ids[2]].status != "PASS":
        return results

    tips = {}

    def read_tip(repo):
        tips[repo.side] = repo.advertised_tip()
        return passed("Advertised branch is readable.")

    access = evaluate((repo.side, lambda repo=repo: read_tip(repo)) for repo in (local, gaas))
    problem = next((access[side] for status in ("ERROR", "FAIL", "BLOCKED")
                    for side in access if access[side].status == status), None)
    if problem:
        results[ids[3]] = problem
        return results
    results[ids[3]] = passed("Both runtimes independently read the approved remote branch.", runtimes=2)
    baseline = cfg.baseline_revision
    if tips["local"] != tips["GAAS"]:
        results[ids[4]] = fail("Remote branch observations disagree. Confirm the intended ref and retry.")
    else:
        def verify_baseline():
            tip = tips["local"]
            for repo in (local, gaas):
                if not repo.has_commit(baseline) or not repo.has_commit(tip) or not repo.ancestor(baseline, tip):
                    failure(f"Cannot establish baseline ancestry in the {repo.side} copy. Verify the approved revision and ref.",
                            side=repo.side)
            return passed("The approved baseline is present in both copies and reachable from the advertised branch.",
                          baseline_revision=baseline, advertised_revision=tip)
        results.update(evaluate(((ids[4], verify_baseline),)))
    return results
