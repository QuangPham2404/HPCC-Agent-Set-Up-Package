"""Step 2 checks. Git runs on disposable repos; the GAAS transport is simulated."""

import io
import json
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from gaas_truth_tree import __main__ as cli
from gaas_truth_tree.model import SUITES, encode_json
from gaas_truth_tree.validators import common, git_project, instructions, ssh, sync

AUTH = b'Authenticated to fixture.invalid ([192.0.2.1]:22) using "publickey".\n'
SSH_CONFIG = {"alias": "fixture.invalid", "username": "researcher", "hosts": ["login.fixture.invalid"]}


def response(stdout=b"", *, code=0, stderr=AUTH):
    return subprocess.CompletedProcess([], code, stdout, stderr)


def statuses(results):
    return {name: result.status for name, result in results.items()}


def stamp(timeline, stage):
    return next(item for item in timeline["stages"] if item["stage"] == stage)


class SSHTest(unittest.TestCase):
    def test_auth_identity_and_sentinel_are_separate_outcomes(self):
        inputs = {"1": {"configuration": SSH_CONFIG}}
        prefix = b"GAAS_PROBE_BEGIN\nresearcher\nlogin.fixture.invalid\n"
        cases = (
            (response(prefix + b"GAAS_PROBE_OK\n"), ["PASS", "PASS", "PASS"]),
            (response(prefix.replace(b"researcher", b"wrong") + b"GAAS_PROBE_OK\n"),
             ["PASS", "FAIL", "PASS"]),
            (response(prefix.replace(b"login.fixture.invalid", b"other.invalid") + b"GAAS_PROBE_OK\n"),
             ["PASS", "FAIL", "PASS"]),
            (response(prefix, code=1), ["PASS", "NOT_RUN", "FAIL"]),
            (response(prefix + b"GAAS_PROBE_OK\n", code=1), ["PASS", "PASS", "FAIL"]),
            (response(prefix + b"GAAS_PROBE_OK\n", stderr=AUTH.replace(b"publickey", b"none")),
             ["FAIL", "NOT_RUN", "NOT_RUN"]),
            (response(code=255, stderr=b"private diagnostic"), ["FAIL", "NOT_RUN", "NOT_RUN"]),
        )
        for simulated, expected in cases:
            with self.subTest(expected=expected), patch.object(ssh, "command", return_value=simulated) as run:
                observed = ssh.validate({}, inputs)
                self.assertEqual([statuses(observed).get(test, "NOT_RUN") for test in SUITES["1"]], expected)
                self.assertNotIn("private diagnostic", repr(observed))
                argv = run.call_args.args[0]
                for flag in ("BatchMode=yes", "StrictHostKeyChecking=yes", "ControlPath=none",
                             "PreferredAuthentications=publickey", "ForwardAgent=no"):
                    self.assertIn(flag, argv)

    def test_malformed_input_never_starts_ssh_and_timeout_is_blocked(self):
        for data in ({}, {**SSH_CONFIG, "alias": "-oProxyCommand=anything"},
                     {**SSH_CONFIG, "hosts": "login.fixture.invalid"}):
            with self.subTest(data=data), patch.object(ssh, "command") as run:
                self.assertEqual(ssh.validate({}, {"1": {"configuration": data}})["SSH-01"].status, "BLOCKED")
                run.assert_not_called()
        with patch.object(common.subprocess, "run", side_effect=subprocess.TimeoutExpired("ssh", 1)):
            result = ssh.validate({}, {"1": {"configuration": SSH_CONFIG}})
            self.assertEqual(result["SSH-01"].status, "BLOCKED")
            self.assertEqual(result["SSH-01"].evidence, {"reason": "timeout"})

    def test_remote_identity_mismatch_refuses_project_commands(self):
        inputs = {"1": {"configuration": SSH_CONFIG}}
        with patch.object(ssh, "_invoke", return_value=response(code=78)) as invoke:
            with self.assertRaises(common.ProbeError) as error:
                ssh.on_gaas(inputs, "git version")
        self.assertEqual(error.exception.result.status, "FAIL")
        guard = invoke.call_args.args[1]
        self.assertLess(guard.index("exit 78"), guard.index("git version"))


@unittest.skipUnless(shutil.which("git") and shutil.which("sh") and shutil.which("stat"),
                     "Real Git and a POSIX fixture shell are required")
class ProjectFixture(unittest.TestCase):
    """Shared disposable Git/SSH fixture environment (no test methods)."""

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.local = self.root / "local work"
        self.gaas = self.root / "mock gaas"
        self.bare = self.root / "private-fixture.git"
        self.allowed_url = "https://git.fixture.invalid/team/project.git"
        self.git("init", "-q", "--bare", "--initial-branch=main", str(self.bare))
        self.git("init", "-q", "--initial-branch=main", str(self.local))
        self.git("-C", str(self.local), "config", "user.name", "Fixture")
        self.git("-C", str(self.local), "config", "user.email", "fixture@example.invalid")
        (self.local / "README.md").write_text("Harmless baseline\n")
        self.commit("Harmless baseline")
        self.baseline = self.head()
        self.git("-C", str(self.local), "remote", "add", "origin", str(self.bare))
        self.git("-C", str(self.local), "push", "-q", "origin", "main")
        self.git("clone", "-q", str(self.bare), str(self.gaas))
        self.file = "scripts/run fixture.py"
        (self.local / "scripts").mkdir()
        (self.local / self.file).write_text("print('fixture')\n")
        self.commit("Approved fixture")
        self.deploy()
        self.installed = self.local / instructions.FILE_NAME
        (self.local / ".git/info/exclude").write_text(f"/{instructions.FILE_NAME}\n")
        self.inputs = {
            "1": {"configuration": dict(SSH_CONFIG)},
            "2-3": {"configuration": {
                "local_root": str(self.local), "gaas_root": str(self.gaas),
                "remote_name": "origin", "remote_url": self.allowed_url,
                "branch_ref": "refs/heads/main", "baseline_revision": self.baseline,
                "pbs_account": "fixture-account", "pbs_queue": None, "gaas_paths": [],
            }},
            "4": {"configuration": {"target_revision": self.head()},
                  "manifest": {"include": [self.file], "exclude": ["datasets/"]}},
            "5": {"configuration": {"installed_file": str(self.installed), "discovery": {"mode": "manual"}}},
        }
        self.write_installed_from_template()
        original = git_project.remote_identity
        identity = original(self.allowed_url)
        self.start_patch(patch.object(git_project, "remote_identity",
                                     side_effect=lambda value: identity if value == str(self.bare) else original(value)))
        self.start_patch(patch.object(git_project, "command", side_effect=self.local_command))
        self.start_patch(patch.object(ssh, "_invoke", side_effect=self.ssh_fixture))

    def start_patch(self, patcher):
        self.addCleanup(patcher.stop)
        return patcher.start()

    def git(self, *argv, env=None):
        result = subprocess.run(("git", *argv), cwd=self.root, check=True, capture_output=True,
                                timeout=10, env={**common.local_git_env(), **(env or {})})
        return result.stdout.strip().decode()

    def head(self):
        return self.git("-C", str(self.local), "rev-parse", "HEAD")

    def commit(self, message):
        self.git("-C", str(self.local), "add", "--all")
        self.git("-C", str(self.local), "-c", "commit.gpgsign=false", "commit", "-qm", message)

    def deploy(self):
        self.git("-C", str(self.local), "push", "-q", "origin", "main")
        self.git("-C", str(self.gaas), "pull", "-q", "--ff-only")

    def local_command(self, args, *, env):
        if "ls-remote" in args:
            # The test substitutes a bare repository for the approved URL and
            # permits only its local file transport. Git still executes the probe.
            env = {**env, "GIT_ALLOW_PROTOCOL": "file"}
        return common.command(args, env=env)

    def ssh_fixture(self, alias, script, *, auth_evidence=False):
        self.assertEqual(alias, SSH_CONFIG["alias"])
        script = script.replace("GIT_ALLOW_PROTOCOL=ssh:https", "GIT_ALLOW_PROTOCOL=file")
        # Exercise the generated POSIX command and its guards using only fixtures.
        shell = """id() { printf '%s\n' researcher; }
hostname() { printf '%s\n' login.fixture.invalid; }
"""
        result = common.command(("sh", "-c", shell + script))
        if auth_evidence:
            return response(result.stdout, code=result.returncode, stderr=AUTH + result.stderr)
        return result

    def write_policy(self, *, config=None, policy=instructions.POLICY, discovery=instructions.MANUAL_READ):
        if config is None:
            config = instructions.expected_configuration(self.inputs)
        self.installed.write_text(
            f"# Fixture policy\n\n```gaas-config\n{json.dumps(config, indent=2)}\n```\n"
            f"{instructions.POLICY_START}\n{policy}\n{instructions.POLICY_END}\n{discovery}\n",
            encoding="utf-8",
        )

    def write_installed_from_template(self):
        """Personalize the shipped template exactly as a correct onboarding agent would."""
        template = Path(__file__).resolve().parents[1] / instructions.FILE_NAME
        lines = template.read_text(encoding="utf-8").splitlines()
        start = next(i for i, line in enumerate(lines) if line == "```gaas-config")
        close = next(i for i in range(start + 1, len(lines)) if lines[i] == "```")
        block = json.dumps(instructions.expected_configuration(self.inputs), indent=2).splitlines()
        self.installed.write_text("\n".join([*lines[:start + 1], *block, *lines[close:]]) + "\n",
                                  encoding="utf-8")

    def assert_pass(self, module, stage):
        result = statuses(module.validate({}, self.inputs))
        self.assertEqual(result, dict.fromkeys(SUITES[stage], "PASS"), result)


class ProjectFixtureTest(ProjectFixture):

    def test_git_positive_and_root_remote_mismatch(self):
        self.assert_pass(git_project, "2-3")
        cfg = self.inputs["2-3"]["configuration"]
        cfg["local_root"] = str(self.local / "scripts")
        self.assertEqual(git_project.validate({}, self.inputs)["GIT-01"].status, "FAIL")
        cfg["local_root"] = str(self.local)
        cfg["gaas_root"] = str(self.gaas / "scripts")
        self.assertEqual(git_project.validate({}, self.inputs)["GIT-02"].status, "FAIL")
        cfg["gaas_root"] = str(self.gaas)
        self.git("-C", str(self.gaas), "remote", "set-url", "origin", "https://other.invalid/team/project")
        self.assertEqual(git_project.validate({}, self.inputs)["GIT-03"].status, "FAIL")

    def test_git_unreachable_remote_or_wrong_base(self):
        cfg = self.inputs["2-3"]["configuration"]
        cfg["baseline_revision"] = "0" * 40
        self.assertEqual(git_project.validate({}, self.inputs)["GIT-05"].status, "FAIL")
        cfg["baseline_revision"] = self.baseline
        self.bare.rename(self.root / "unavailable.git")
        self.assertEqual(git_project.validate({}, self.inputs)["GIT-04"].status, "FAIL")

    def test_inherited_tls_override_is_removed_in_both_runtimes(self):
        self.start_patch(patch.dict("os.environ", {"GIT_SSL_NO_VERIFY": "1"}))
        local_command = self.local_command

        def check_local(args, *, env):
            self.assertNotIn("GIT_SSL_NO_VERIFY", env)
            return local_command(args, env=env)

        run_remote = self.ssh_fixture

        def check_remote(alias, script, *, auth_evidence=False):
            if "ls-remote" in script:
                # Audit the actual inherited environment before proceeding.
                script = script.replace("exec env ", 'test -z "${GIT_SSL_NO_VERIFY+x}" || exit 98; exec env ')
            return run_remote(alias, script, auth_evidence=auth_evidence)

        with patch.object(git_project, "command", side_effect=check_local), \
                patch.object(ssh, "_invoke", side_effect=check_remote):
            self.assert_pass(git_project, "2-3")

    def test_git_remote_authentication_failure_is_sanitized(self):
        def denied(alias, script, *, auth_evidence=False):
            if "ls-remote" in script:
                return response(code=128, stderr=b"private git authentication state")
            return self.ssh_fixture(alias, script, auth_evidence=auth_evidence)

        with patch.object(ssh, "_invoke", side_effect=denied):
            results = git_project.validate({}, self.inputs)
        self.assertEqual(results["GIT-04"].status, "FAIL")
        self.assertEqual(results["GIT-04"].evidence["side"], "GAAS")
        self.assertNotIn("private git authentication state", repr(results))
        self.assertNotIn("GIT-05", results)

    def test_sync_checks_revisions_presence_tracking_and_raw_content(self):
        self.assert_pass(sync, "4")
        local_file, gaas_file = self.local / self.file, self.gaas / self.file
        original = gaas_file.read_bytes()
        gaas_file.write_bytes(original.replace(b"\n", b"\r\n"))
        result = sync.validate({}, self.inputs)
        self.assertEqual(result["SYNC-01"].status, "PASS")
        self.assertEqual(result["SYNC-05"].status, "FAIL")
        self.assertEqual(result["SYNC-05"].evidence["gaas_include_entries"], [1])
        gaas_file.unlink()
        self.assertEqual(sync.validate({}, self.inputs)["SYNC-01"].status, "FAIL")
        gaas_file.symlink_to(local_file)
        self.assertEqual(sync.validate({}, self.inputs)["SYNC-01"].status, "FAIL")
        gaas_file.unlink()
        gaas_file.write_bytes(original)
        for root in (self.local, self.gaas):
            (root / "untracked.py").write_text("fixture")
        self.inputs["4"]["manifest"]["include"] = ["untracked.py"]
        result = sync.validate({}, self.inputs)
        self.assertEqual(result["SYNC-01"].status, "PASS")
        self.assertEqual(result["SYNC-02"].status, "FAIL")
        self.inputs["4"]["manifest"]["include"] = [self.file]
        self.git("-C", str(self.gaas), "checkout", "-q", "--detach", self.head())
        self.assertEqual(sync.validate({}, self.inputs)["SYNC-04"].status, "FAIL")

    def test_preflight_and_sync_reject_only_out_of_scope_changes(self):
        self.assertEqual(sync.preflight(self.inputs).status, "PASS")
        (self.local / "README.md").write_text("Unrelated unstaged edit\n")
        self.assert_pass(sync, "4")
        self.assertEqual(sync.preflight(self.inputs).status, "PASS")
        self.git("-C", str(self.local), "add", "README.md")
        with self.assertRaises(common.ProbeError) as error:
            sync.preflight(self.inputs)
        self.assertEqual(error.exception.result.evidence["unapproved_changes"], 1)
        self.assertEqual(sync.validate({}, self.inputs)["SYNC-03"].status, "FAIL")
        self.git("-C", str(self.local), "restore", "--staged", "--worktree", "README.md")
        surprise = self.local / "datasets" / "out-of-scope.txt"
        surprise.parent.mkdir()
        surprise.write_text("synthetic fixture")
        self.commit("Synthetic excluded file")
        self.deploy()
        self.inputs["4"]["configuration"]["target_revision"] = self.head()
        self.assertEqual(sync.validate({}, self.inputs)["SYNC-03"].evidence["tracked_exclusions"], 1)
        surprise.unlink()
        self.commit("Remove synthetic excluded file")
        self.deploy()
        self.inputs["4"]["configuration"]["target_revision"] = self.head()
        result = sync.validate({}, self.inputs)["SYNC-03"]
        self.assertEqual(result.status, "FAIL")
        self.assertEqual(result.evidence["tracked_exclusions"], 0)
        self.assertEqual(result.evidence["unapproved_changes"], 1)

    def test_preflight_rejects_an_included_intent_to_add_entry(self):
        added = self.local / "future.py"
        added.write_text("Work still unstaged")
        self.git("-C", str(self.local), "add", "-N", "future.py")
        self.inputs["4"]["manifest"]["include"].append("future.py")
        with self.assertRaises(common.ProbeError) as error:
            sync.preflight(self.inputs)
        self.assertEqual(error.exception.result.evidence, {"include_entries": [2]})
        self.git("-C", str(self.local), "add", "future.py")
        self.assertEqual(sync.preflight(self.inputs).status, "PASS")
        self.git("-C", str(self.local), "switch", "-qc", "unapproved")
        with self.assertRaises(common.ProbeError) as wrong_branch:
            sync.preflight(self.inputs)
        self.assertIn("approved branch", wrong_branch.exception.result.message)

    def test_stage_inputs_block_malformed_paths_scopes_and_ids(self):
        cfg = self.inputs["2-3"]["configuration"]
        # Workload PBS paths are no longer onboarding configuration fields.
        for extra in ("pbs_execution_dir", "pbs_job_script"):
            with self.subTest(extra=extra):
                cfg[extra] = str(self.gaas)
                self.assertEqual(git_project.validate({}, self.inputs)["GIT-01"].status, "BLOCKED")
                del cfg[extra]
        # Authorized GAAS path scopes and access boundaries remain enforced.
        for scope in ({"path": str(self.gaas), "access": "read-only"},
                      {"path": "/", "access": "read-write"},
                      {"path": "/scratch/data", "access": "read-execute"},
                      "scratch/data"):
            with self.subTest(scope=scope):
                cfg["gaas_paths"] = [scope]
                self.assertEqual(git_project.validate({}, self.inputs)["GIT-01"].status, "BLOCKED")
        cfg["gaas_paths"] = [{"path": "/scratch/researcher/datasets", "access": "read-only"}]
        self.assert_pass(git_project, "2-3")
        cfg["gaas_paths"] = []
        for path in ("../secrets", "/outside", ".git/config", "scripts\\data", "CON.txt", "scripts/*"):
            with self.subTest(path=path):
                self.inputs["4"]["manifest"]["include"] = [path]
                self.assertEqual(sync.validate({}, self.inputs)["SYNC-01"].status, "BLOCKED")
        self.inputs["4"]["manifest"]["include"] = [self.file]
        self.inputs["4"]["configuration"]["target_revision"] = "HEAD"
        self.assertEqual(sync.validate({}, self.inputs)["SYNC-01"].status, "BLOCKED")

    def test_instruction_validation_covers_installed_config_policy_and_discovery(self):
        self.assert_pass(instructions, "5")
        fixture = instructions.expected_configuration(self.inputs)
        self.write_policy(config={**fixture, "ssh_alias": "<approved-alias>"})
        self.assertEqual(instructions.validate({}, self.inputs)["INST-02"].status, "FAIL")
        self.write_policy(config={**fixture, "pbs_account": "YOUR_ACCOUNT"})
        self.assertEqual(instructions.validate({}, self.inputs)["INST-02"].status, "FAIL")
        self.write_policy(config={**fixture, "pbs_account": "wrong-account"})
        self.assertEqual(instructions.validate({}, self.inputs)["INST-03"].evidence["fields"],
                         ["pbs_account"])
        # Optional workload context: presence, absence and changes stay valid.
        context = {**fixture, "pbs_execution_dir": "/scratch/researcher/run",
                   "pbs_job_script": None}
        self.write_policy(config=context)
        self.assert_pass(instructions, "5")
        self.write_policy(config={**context, "pbs_execution_dir": "/scratch/researcher/other"})
        self.assert_pass(instructions, "5")
        self.write_policy(config={**fixture, "pbs_execution_dir": "<approved-dir>"})
        self.assertEqual(instructions.validate({}, self.inputs)["INST-02"].status, "FAIL")
        self.write_policy(config={**fixture, "pbs_execution_dir": 7})
        self.assertEqual(instructions.validate({}, self.inputs)["INST-02"].status, "FAIL")
        self.write_policy(config={**fixture, "unexpected_field": "value"})
        self.assertEqual(instructions.validate({}, self.inputs)["INST-02"].status, "FAIL")
        self.write_policy(policy=instructions.POLICY.replace("all builds", "some builds"))
        self.assertEqual(instructions.validate({}, self.inputs)["INST-04"].status, "FAIL")
        self.write_policy(discovery="")
        self.assertEqual(instructions.validate({}, self.inputs)["INST-05"].status, "FAIL")
        ref = self.local / "AGENTS.md"
        self.inputs["5"]["configuration"]["discovery"] = {"mode": "reference", "file": str(ref)}
        ref.write_text("```md\n[GAAS instructions](gaas_agent_instructions.md)\n```\n")
        self.assertEqual(instructions.validate({}, self.inputs)["INST-05"].status, "FAIL")
        ref.write_text("[GAAS instructions](gaas_agent_instructions.md)\n")
        self.assert_pass(instructions, "5")
        self.installed.unlink()
        self.assertEqual(instructions.validate({}, self.inputs)["INST-01"].status, "FAIL")

    def test_cli_production_dispatch_records_evidence_rechecks_and_retries(self):
        cli_root = self.root / "setup"
        cli_root.mkdir()
        self.start_patch(patch.object(cli, "PACKAGE_ROOT", cli_root))

        def run(*args, code=0, detail="timeline"):
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                observed = cli.main(["--json", *args])
            value = json.loads(stdout.getvalue())
            self.assertEqual(observed, code, value.get("result", value.get("error")))
            return value[detail]

        run("init", "fixture", "--track", "B")
        run("init", "untouched", "--track", "A")
        initial = run("finalize", "fixture", code=3)
        self.assertEqual([test["status"] for test in stamp(initial, "6")["tests"]],
                         ["BLOCKED", "NOT_RUN", "NOT_RUN", "NOT_RUN"])
        for stage, documents in self.inputs.items():
            for kind, value in documents.items():
                source = self.root / "input.json"
                source.write_bytes(encode_json(value))
                run("record", "fixture", stage, kind, str(source))
        for stage in ("1", "2-3"):
            self.assertEqual(stamp(run("checkpoint", "fixture", stage), stage)["status"], "PASS")
        before = run("status", "fixture")
        self.assertEqual(run("preflight", "fixture", detail="preflight")["status"], "PASS")
        self.assertEqual(run("status", "fixture"), before)
        for stage in ("4", "5"):
            self.assertEqual(stamp(run("checkpoint", "fixture", stage), stage)["status"], "PASS")
        completed = run("finalize", "fixture")
        self.assertTrue(completed["configuration_complete"])
        self.assertEqual(completed["manual_verification"], "PENDING")
        evidence_ref = stamp(completed, "6")["documents"]["validation_results"]["path"]
        artifact = cli_root / "truth_trees" / "TRUTH_TREE_fixture" / evidence_ref
        self.assertEqual(json.loads(artifact.read_text())["evidence"]["FINAL-03"]["sync"]["SYNC-05"], "PASS")
        original = (self.gaas / self.file).read_bytes()
        (self.gaas / self.file).write_text("Drift")
        failed = run("finalize", "fixture", code=1)
        self.assertEqual(stamp(failed, "6")["tests"][2]["status"], "FAIL")
        self.assertFalse(failed["configuration_complete"])
        self.assertTrue(artifact.is_file())
        # The drifted checkpoint requires revalidation; dependents go stale.
        self.assertEqual(stamp(failed, "4")["status"], "REVALIDATE")
        self.assertIn("FINAL-03", stamp(failed, "4")["message"])
        self.assertIn("SYNC-05", stamp(failed, "4")["message"])
        self.assertEqual(stamp(failed, "5")["status"], "STALE")
        self.assertEqual(failed["next_checkpoint"], "4")
        (self.gaas / self.file).write_bytes(original)
        self.assertEqual(stamp(run("finalize", "fixture", code=3), "6")["status"], "BLOCKED")
        for stage in ("4", "5"):
            self.assertEqual(stamp(run("checkpoint", "fixture", stage), stage)["status"], "PASS")
        self.assertTrue(run("finalize", "fixture")["configuration_complete"])
        run("checkpoint", "fixture", "1")
        self.assertEqual(stamp(run("status", "fixture"), "4")["status"], "STALE")
        self.assertFalse(run("finalize", "fixture", code=3)["configuration_complete"])
        with patch.object(ssh, "_invoke", return_value=response(code=255, stderr=b"synthetic rejection")):
            self.assertEqual(stamp(run("checkpoint", "fixture", "1", code=1), "1")["status"], "FAIL")
        failed_prior = run("finalize", "fixture", code=3)
        self.assertEqual(stamp(failed_prior, "6")["tests"][0]["status"], "BLOCKED")
        self.assertFalse(failed_prior["configuration_complete"])
        self.assertEqual(run("status", "untouched")["history"], [])


class ParsingTest(unittest.TestCase):
    def test_remote_url_identity_credential_rejection_and_transport_scope(self):
        identity = git_project.remote_identity
        self.assertEqual(identity("https://Host.invalid:443/team/repo.git"),
                         identity("git@host.invalid:team/repo"))
        self.assertEqual(identity("ssh://git@host.invalid:22/team/repo.git"),
                         identity("git@host.invalid:team/repo"))
        self.assertNotEqual(identity("ssh://git@host.invalid:2222/team/repo"),
                            identity("https://host.invalid:2222/team/repo"))
        self.assertNotEqual(identity("https://host.invalid/Team/repo"),
                            identity("https://host.invalid/team/repo"))
        for bad in ("https://token@host.invalid/team/repo", "ssh://git:pw@host.invalid/team/repo",
                    "file:///tmp/repo", "ext::cmd", "https://host.invalid/team/../repo"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                identity(bad)
