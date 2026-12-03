import errno
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from gaas_truth_tree import storage
from gaas_truth_tree.model import (STAGES, SUITES, IntegrityError, InvalidInput,
                                   aggregate, document_path, encode_json, make_timeline)
from gaas_truth_tree.service import CheckResult, _checkpoint, record
from gaas_truth_tree.storage import Store


CONFIG = b'{"alias":"fixture-host","user":"fixture-user"}'
MANIFEST = b'{"include":["fixture.py"]}'


def stage_stamp(timeline, stage):
    return next(stamp for stamp in timeline["stages"] if stamp["stage"] == stage)


def passes(stage):
    def validator(identity, inputs):
        return {test_id: CheckResult("PASS", "Fixture verified outcome.",
                                     {"fixture": test_id})
                for test_id in SUITES[stage]}
    return validator


class ModelTest(unittest.TestCase):
    def test_aggregate_status_precedence(self):
        for statuses, expected in (
            (("PASS", "PASS"), "PASS"),
            (("PASS", "NOT_RUN"), "NOT_RUN"),
            (("NOT_RUN", "BLOCKED"), "BLOCKED"),
            (("BLOCKED", "FAIL"), "FAIL"),
            (("FAIL", "ERROR"), "ERROR"),
        ):
            with self.subTest(statuses=statuses):
                self.assertEqual(aggregate([{"status": status} for status in statuses]), expected)
        with self.assertRaises(ValueError):
            aggregate([])


class DirectoryCreationTest(unittest.TestCase):
    def test_directory_creation_modes(self):
        # Exercise both branches without changing the host OS or real ACLs.
        for platform, expected in (
            ("nt", {"exist_ok": True}),
            ("posix", {"mode": 0o700, "exist_ok": True}),
        ):
            with self.subTest(platform=platform):
                path = Mock()
                with patch.object(storage, "os", SimpleNamespace(name=platform)), \
                     patch.object(storage, "_plain_path", side_effect=[False, True]) as plain, \
                     patch.object(storage, "_sync_directory") as sync:
                    storage._directory(path)
                path.mkdir.assert_called_once_with(**expected)
                self.assertEqual(plain.call_count, 2)
                plain.assert_called_with(path, directory=True)
                sync.assert_called_once_with(path.parent)

    def test_existing_directory_permissions_are_not_changed(self):
        path = Mock()
        with patch.object(storage, "_plain_path", return_value=True), \
             patch.object(storage, "_sync_directory") as sync:
            storage._directory(path)
        path.mkdir.assert_not_called()
        sync.assert_not_called()


class TreeTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = Store(Path(self.temp.name) / "truth_trees")
        self.lease = self.store.project("sample", create=True)
        self.project = self.lease.__enter__()
        self.addCleanup(self.lease.__exit__, None, None, None)
        self.initial = self.project.initialize("A")

    def configure(self, stage):
        record(self.project, stage, "configuration", CONFIG)
        if stage == "4":
            record(self.project, stage, "manifest", MANIFEST)

    def attempt(self, stage, validator=None):
        result = _checkpoint(self.project, stage, {stage: validator or passes(stage)})
        return stage_stamp(result, stage)

    def complete(self):
        for stage in SUITES:
            if stage != "6":
                self.configure(stage)
            self.assertEqual(self.attempt(stage)["status"], "PASS")
        return self.project.load()

    def test_identity_order_duplicate_and_isolation(self):
        self.assertEqual([stamp["stage"] for stamp in self.initial["stages"]], list(STAGES))
        self.assertEqual(self.project.initialize("A"), self.initial)
        with self.assertRaises(InvalidInput):
            self.project.initialize("B")
        for invalid in ("../outside", "UPPER", "a/b", "", "a\\b", "a.b", "a" * 64):
            with self.subTest(invalid=invalid), self.assertRaises(InvalidInput):
                with self.store.project(invalid, create=True):
                    self.fail("Unexpected project")
        record(self.project, "0", "configuration", CONFIG)
        with self.store.project("other", create=True) as other:
            self.assertEqual(other.initialize("B")["history"], [])
            other.timeline_path.write_bytes(self.project.timeline_path.read_bytes())
            with self.assertRaises(IntegrityError):
                other.load()
        self.assertEqual(len(self.project.load()["history"]), 1)

    def test_stage_zero_is_recorded_and_has_no_checkpoint(self):
        with self.assertRaises(InvalidInput):
            self.attempt("0")
        self.configure("1")
        self.assertEqual(self.attempt("1")["status"], "PASS")
        self.assertEqual(stage_stamp(self.project.load(), "0")["status"], "PENDING")
        timeline = record(self.project, "0", "agent_decisions", b"# Environment explored")
        self.assertEqual(stage_stamp(timeline, "0")["status"], "RECORDED")
        self.assertEqual(stage_stamp(timeline, "1")["status"], "PASS")

    def test_reports_and_inputs_cannot_set_pass(self):
        record(self.project, "0", "agent_decisions", b"# PASS")
        record(self.project, "1", "human_decisions", b"# Approved, PASS")
        timeline = record(self.project, "1", "configuration", b'{"status":"PASS"}')
        for stage in SUITES:
            self.assertEqual(stage_stamp(timeline, stage)["status"], "PENDING")
        self.assertFalse(timeline["configuration_complete"])

    def test_record_shape_and_history(self):
        for payload in (b'[]', b'{}', b'', b'{"x":NaN}', b'{"x":1e999}', b'{"x":1,"x":2}', b'\xff'):
            with self.subTest(payload=payload), self.assertRaises(InvalidInput):
                record(self.project, "1", "configuration", payload)
        for stage, kind, payload in (
            ("1", "agent_decisions", b"   "), ("1", "manifest", MANIFEST),
            ("1", "validation_results", b'{"status":"PASS"}'),
        ):
            with self.assertRaises(InvalidInput):
                record(self.project, stage, kind, payload)
        self.assertEqual(self.project.load()["history"], [])
        first = record(self.project, "1", "agent_decisions", b"# First decision\n")
        second = record(self.project, "1", "agent_decisions", b"# Revised decision\n")
        current = stage_stamp(second, "1")["documents"]["agent_decisions"]
        self.assertEqual(current["origin"], "agent_reported")
        for saved, expected in ((first, "# First decision\n"), (second, "# Revised decision\n")):
            path = saved["history"][-1]["path"]
            self.assertFalse(Path(path).is_absolute())
            self.assertEqual((self.project.root / path).read_text(), expected)
        self.assertEqual(second, record(self.project, "1", "agent_decisions", b"# Revised decision\n"))

    def test_missing_inputs_or_prerequisites_skip_validator(self):
        def forbidden(*args):
            self.fail("Validator called on blocked stage")
        self.assertEqual(self.attempt("1", forbidden)["status"], "BLOCKED")
        self.configure("2-3")
        self.assertEqual(self.attempt("2-3", forbidden)["status"], "BLOCKED")
        self.assertEqual(self.attempt("6", forbidden)["status"], "BLOCKED")
        self.configure("1")
        self.attempt("1")
        self.attempt("2-3")
        record(self.project, "4", "configuration", CONFIG)
        result = self.attempt("4", forbidden)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("manifest", result["message"])
        self.assertFalse(self.project.load()["configuration_complete"])

    def test_results_retry_and_history(self):
        self.configure("1")
        outcomes = {"SSH-01": CheckResult("PASS", "Fixture succeeded"),
                    "SSH-02": CheckResult("FAIL", "Fixture identity mismatch")}
        failed = self.attempt("1", lambda *args: outcomes)
        self.assertEqual(failed["status"], "FAIL")
        self.assertEqual([test["status"] for test in failed["tests"]], ["PASS", "FAIL", "NOT_RUN"])
        self.assertEqual(self.attempt("6")["status"], "BLOCKED")
        success = self.attempt("1")
        self.assertEqual(success["status"], "PASS")
        evidence_path = success["tests"][0]["evidence_path"]
        evidence = json.loads((self.project.root / evidence_path).read_bytes())
        self.assertEqual(evidence["evidence"]["SSH-01"]["fixture"], "SSH-01")
        first_attempt = self.project.load()["history"][failed["latest_attempt"] - 1]
        self.assertEqual(first_attempt["status"], "FAIL")
        self.assertTrue((self.project.root / first_attempt["path"]).is_file())
        self.assertEqual(self.attempt("1", lambda *args: outcomes)["status"], "FAIL")
        self.assertEqual(stage_stamp(self.project.load(), "1")["status"], "FAIL")

    def test_missing_malformed_and_error_results_fail_closed(self):
        self.configure("1")
        cases = [
            ({}, "NOT_RUN"),
            ({"SSH-01": CheckResult("BLOCKED", "Fixture blocked")}, "BLOCKED"),
            ({"SSH-01": CheckResult("PENDING", "Unexpected status")}, "ERROR"),
            ({"BOGUS": CheckResult("PASS", "Unexpected ID")}, "ERROR"),
            ({"SSH-01": {"status": "PASS", "message": "untyped result"}}, "ERROR"),
        ]
        for results, expected in cases:
            with self.subTest(expected=expected, results=results):
                self.assertEqual(self.attempt("1", lambda *args: results)["status"], expected)

        def bad_validator(*args):
            raise RuntimeError("sensitive fixture details")
        result = self.attempt("1", bad_validator)
        self.assertEqual(result["status"], "ERROR")
        self.assertNotIn("sensitive fixture details", self.project.timeline_path.read_text())

    def test_finalization_and_transitive_staleness(self):
        completed = self.complete()
        self.assertTrue(completed["configuration_complete"])
        self.assertEqual(completed["manual_verification"], "PENDING")
        self.assertEqual(completed, record(self.project, "1", "configuration",
                                         b'{"user":"fixture-user", "alias":"fixture-host"}'))
        report = record(self.project, "1", "human_decisions", b"# Reuse settings")
        self.assertTrue(report["configuration_complete"])
        changed = record(self.project, "4", "manifest", b'{"include":["changed.py"]}')
        self.assertEqual([stage_stamp(changed, stage)["status"] for stage in SUITES],
                         ["PASS", "PASS", "STALE", "STALE", "STALE"])
        self.assertFalse(changed["configuration_complete"])
        self.assertEqual(changed["next_checkpoint"], "4")
        self.assertEqual(stage_stamp(changed, "4")["tests"], [])
        self.assertNotIn("validation_results", stage_stamp(changed, "4")["documents"])
        self.assertEqual(self.attempt("6")["status"], "BLOCKED")
        for stage in ("4", "5", "6"):
            self.assertEqual(self.attempt(stage)["status"], "PASS")
        self.assertTrue(self.project.load()["configuration_complete"])
        self.assertEqual(self.attempt("1")["status"], "PASS")
        self.assertEqual(stage_stamp(self.project.load(), "6")["status"], "STALE")
        self.assertFalse(self.project.load()["configuration_complete"])
        for stage in ("2-3", "4", "5", "6"):
            self.assertEqual(self.attempt(stage)["status"], "PASS")
        record(self.project, "0", "configuration", b'{"runtime":"different"}')
        self.assertTrue(all(stage_stamp(self.project.load(), stage)["status"] == "STALE"
                            for stage in SUITES))

    def test_fixture_receives_current_snapshots_and_failed_final_recheck(self):
        self.complete()

        def validator(identity, inputs):
            if identity["id"] != "sample" or inputs["4"]["manifest"] != json.loads(MANIFEST):
                raise ValueError("Fixture did not receive current inputs")
            results = passes("6")(identity, inputs)
            results["FINAL-02"] = CheckResult("FAIL", "Fixture invariant drift.")
            return results

        final = self.attempt("6", validator)
        self.assertEqual(final["status"], "FAIL")
        self.assertEqual(final["message"], "Fixture invariant drift.")
        self.assertFalse(self.project.load()["configuration_complete"])
        # A failure without the software revalidation marker is only a failed
        # finalization attempt; it does not by itself refute Stage 1.
        self.assertEqual(stage_stamp(self.project.load(), "1")["status"], "PASS")

    def _drifted(self, test_id, stage, failures):
        return CheckResult(
            "FAIL", f"Rechecks did not pass. Failing tests: {', '.join(failures)}.",
            {"subtests": {}, "revalidate_stage": stage,
             "failing_tests": [{"id": test, "status": "FAIL", "message": f"{test} drifted."}
                               for test in failures]})

    def test_failed_finalization_recheck_marks_revalidation(self):
        self.complete()
        final = self.attempt("6", lambda *args: {**passes("6")(*args),
                                                 "FINAL-02": self._drifted("FINAL-02", "1", ["SSH-02"])})
        self.assertEqual(final["status"], "FAIL")
        timeline = self.project.load()
        first = stage_stamp(timeline, "1")
        self.assertEqual(first["status"], "REVALIDATE")
        self.assertIn("FINAL-02", first["message"])
        self.assertIn("SSH-02", first["message"])
        self.assertEqual(first["tests"], [])
        self.assertNotIn("validation_results", first["documents"])
        self.assertIsNotNone(first["latest_attempt"])
        for stage in ("2-3", "4", "5"):
            self.assertEqual(stage_stamp(timeline, stage)["status"], "STALE")
        self.assertEqual(timeline["next_checkpoint"], "1")
        self.assertFalse(timeline["configuration_complete"])
        self.assertEqual(timeline["manual_verification"], "NOT_READY")
        # Historical results and validation evidence remain readable.
        history = timeline["history"]
        self.assertEqual(len(history), 11)
        prior = history[first["latest_attempt"] - 1]
        self.assertEqual(prior["status"], "PASS")
        self.assertTrue((self.project.root / prior["path"]).is_file())
        final_event = history[-1]
        self.assertEqual(final_event["revalidation"],
                         [{"stage": "1", "test": "FINAL-02", "failing_tests": ["SSH-02"]}])
        evidence = json.loads((self.project.root / final_event["path"]).read_bytes())
        self.assertEqual(evidence["evidence"]["FINAL-02"]["failing_tests"][0]["message"], "SSH-02 drifted.")
        # Recovery reruns the affected checkpoint, then the stale dependents.
        self.assertEqual(self.attempt("6")["status"], "BLOCKED")
        self.assertEqual(self.attempt("1")["status"], "PASS")
        for stage in ("2-3", "4", "5", "6"):
            self.assertEqual(self.attempt(stage)["status"], "PASS")
        restored = self.project.load()
        self.assertTrue(restored["configuration_complete"])
        self.assertIsNone(restored["next_checkpoint"])

    def test_failed_finalization_recheck_marks_each_affected_stage(self):
        self.complete()

        def validator(*args):
            results = passes("6")(*args)
            results["FINAL-02"] = self._drifted("FINAL-02", "1", ["SSH-01"])
            results["FINAL-04"] = self._drifted("FINAL-04", "5", ["INST-04"])
            return results

        final = self.attempt("6", validator)
        self.assertEqual(final["status"], "FAIL")
        timeline = self.project.load()
        self.assertEqual(stage_stamp(timeline, "1")["status"], "REVALIDATE")
        self.assertEqual(stage_stamp(timeline, "5")["status"], "REVALIDATE")
        for stage in ("2-3", "4"):
            self.assertEqual(stage_stamp(timeline, stage)["status"], "STALE")
        self.assertEqual(timeline["next_checkpoint"], "1")
        # An intermediate affected stage stales only its own dependents, and a
        # rechecked stage that still holds keeps its PASS.
        for stage in ("1", "2-3", "4", "5"):
            self.attempt(stage)
        final = self.attempt("6", lambda *args: {**passes("6")(*args),
                                                 "FINAL-03": self._drifted("FINAL-03", "4", ["SYNC-05"])})
        self.assertEqual(final["status"], "FAIL")
        timeline = self.project.load()
        self.assertEqual(stage_stamp(timeline, "4")["status"], "REVALIDATE")
        self.assertEqual(stage_stamp(timeline, "5")["status"], "STALE")
        self.assertEqual(stage_stamp(timeline, "2-3")["status"], "PASS")
        self.assertEqual(timeline["next_checkpoint"], "4")

    def test_revalidation_projection_rejects_contradictory_events(self):
        self.complete()

        def revalidation(stage="1", test="FINAL-02", failing=None):
            return [{"stage": stage, "test": test, "failing_tests": failing or ["SSH-02"]}]

        # A passing finalization can never carry a revalidation.
        passed = json.loads(json.dumps(self.project.load()["history"]))
        passed[-1]["revalidation"] = revalidation()
        with self.assertRaises(ValueError):
            make_timeline(self.project.load()["project"], passed)

        drifted = self.attempt("6", lambda *args: {**passes("6")(*args),
                                                   "FINAL-02": self._drifted("FINAL-02", "1", ["SSH-02"])})
        self.assertEqual(drifted["status"], "FAIL")
        base = self.project.load()

        def forged(**changes):
            history = json.loads(json.dumps(base["history"]))
            history[-1].update(changes)
            return base["project"], history

        cases = (
            {"revalidation": revalidation(test="FINAL-01")},
            {"revalidation": revalidation(failing=["SSH-99"])},
            {"revalidation": revalidation(stage="0")},
            {"revalidation": revalidation() + revalidation()},
        )
        for changes in cases:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                make_timeline(*forged(**changes))
        # Affected stages must be listed in stage order.
        for stage in ("1", "2-3", "4", "5"):
            self.attempt(stage)
        both = self.attempt("6", lambda *args: {**passes("6")(*args),
                                                "FINAL-02": self._drifted("FINAL-02", "1", ["SSH-01"]),
                                                "FINAL-04": self._drifted("FINAL-04", "5", ["INST-04"])})
        self.assertEqual(both["status"], "FAIL")
        history = json.loads(json.dumps(self.project.load()["history"]))
        history[-1]["revalidation"] = list(reversed(history[-1]["revalidation"]))
        with self.assertRaises(ValueError):
            make_timeline(base["project"], history)

    def test_revalidation_requires_complete_passing_prerequisites(self):
        for stage in ("1", "2-3", "4"):
            self.configure(stage)
            self.attempt(stage)
        # Stage 5 was never attempted, so finalization could not have rechecked
        # anything. A forged revalidation event must be rejected on replay.
        when = "2026-12-01T00:00:00+00:00"
        history = json.loads(json.dumps(self.project.load()["history"]))
        event = {"stage": "6", "timestamp": when, "action": "attempt",
                 "kind": "validation_results", "sha256": "0" * 64, "status": "FAIL",
                 "message": "Forged finalization.",
                 "tests": [{"id": test, "status": "FAIL", "message": "Forged.", "timestamp": when}
                           for test in SUITES["6"]],
                 "revalidation": [{"stage": "1", "test": "FINAL-02", "failing_tests": ["SSH-02"]}]}
        event["path"] = document_path("6", "validation_results", len(history) + 1, event["sha256"])
        with self.assertRaises(ValueError):
            make_timeline(self.project.load()["project"], [*history, event])

    def test_validator_input_scope_matches_invalidation_direction(self):
        self.configure("1")
        self.configure("4")
        record(self.project, "0", "configuration", b'{"runtime":"fixture"}')

        def validator(identity, inputs):
            self.assertEqual(set(inputs), {"0", "1"})
            self.assertEqual(inputs["0"]["configuration"]["runtime"], "fixture")
            self.assertEqual(inputs["1"]["configuration"], json.loads(CONFIG))
            return passes("1")(identity, inputs)

        self.assertEqual(self.attempt("1", validator)["status"], "PASS")
        timeline = record(self.project, "4", "manifest", b'{"include":["changed.py"]}')
        self.assertEqual(stage_stamp(timeline, "1")["status"], "PASS")

    def test_interrupted_publication_recovers_and_retains_previous_attempt(self):
        self.configure("1")
        self.attempt("1")
        old = self.project.load()
        replace = os.replace

        def interrupt_timeline(source, target):
            if target == self.project.timeline_path:
                raise OSError(errno.EIO, "Injected timeline replace failure")
            return replace(source, target)

        with patch.object(storage.os, "replace", side_effect=interrupt_timeline):
            with self.assertRaises(OSError):
                record(self.project, "1", "configuration", b'{"version":2}')
        self.assertEqual(self.project.load(), old)
        self.assertEqual(len(list(self.project.root.glob("docs/configuration/*.json"))), 2)
        updated = record(self.project, "1", "configuration", b'{"version":2}')
        self.assertEqual(len(list(self.project.root.glob("docs/configuration/*.json"))), 2)
        self.assertEqual(stage_stamp(updated, "1")["status"], "STALE")
        self.assertEqual(updated["history"][:-1], old["history"])
        self.assertEqual(list(self.project.root.glob(".pending-*")), [])

    def test_failed_checkpoint_publication_never_exposes_pass(self):
        self.configure("1")
        old = self.project.load()
        write = storage._atomic_write

        def interrupt_timeline(path, data):
            if path == self.project.timeline_path:
                raise KeyboardInterrupt
            write(path, data)

        with patch.object(storage, "_atomic_write", side_effect=interrupt_timeline):
            with self.assertRaises(KeyboardInterrupt):
                self.attempt("1")
        self.assertEqual(self.project.load(), old)
        self.assertEqual(self.attempt("1")["status"], "PASS")

    def test_incomplete_init_and_corrupt_json(self):
        with self.store.project("partial", create=True) as project:
            (project.root / ".pending-interrupted").write_bytes(b"{")
            self.assertEqual(project.initialize("B")["history"], [])
        self.project.timeline_path.write_bytes(b"{")
        with self.assertRaises(IntegrityError):
            self.project.load()
        with self.assertRaises(IntegrityError):
            self.project.initialize("A")

    def test_integrity_missing_changed_traversal_and_inconsistent_summary(self):
        self.configure("1")
        result = self.attempt("1")
        saved = self.project.timeline_path.read_bytes()
        path = self.project.root / result["documents"]["validation_results"]["path"]
        evidence = path.read_bytes()
        path.unlink()
        with self.assertRaisesRegex(IntegrityError, "Missing document"):
            self.project.load()
        path.write_text("{}")
        with self.assertRaisesRegex(IntegrityError, "Document content changed"):
            self.project.load()
        path.write_bytes(evidence)
        for forged in ("../elsewhere", "/elsewhere", "docs\\configuration\\other.json"):
            timeline = json.loads(saved)
            timeline["history"][-1]["path"] = forged
            self.project.timeline_path.write_bytes(encode_json(timeline))
            with self.assertRaises(IntegrityError):
                self.project.load()
        for forged in (True, 0):
            timeline = json.loads(saved)
            timeline["configuration_complete"] = forged
            self.project.timeline_path.write_bytes(encode_json(timeline))
            with self.assertRaises(IntegrityError):
                self.project.load()

    def test_rejects_symlink_document_and_project(self):
        self.configure("1")
        path = self.project.root / self.project.load()["history"][-1]["path"]
        external = Path(self.temp.name) / "external.json"
        external.write_bytes(path.read_bytes())
        probe = Path(self.temp.name) / "probe"
        try:
            probe.symlink_to(external)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks unavailable")
        path.unlink()
        path.symlink_to(external)
        with self.assertRaises(IntegrityError):
            self.project.load()
        alias = self.store.root / "TRUTH_TREE_alias"
        alias.symlink_to(self.project.root, target_is_directory=True)
        with self.assertRaises(IntegrityError):
            with self.store.project("alias"):
                self.fail("Unexpected project")

    def test_concurrent_process_is_rejected_and_lock_is_released(self):
        cmd = [sys.executable, "-c",
               "from pathlib import Path; import sys\n"
               "from gaas_truth_tree.storage import Store\n"
               "from gaas_truth_tree.model import TreeError\n"
               "try:\n"
               "    with Store(Path(sys.argv[1])).project('sample') as p: p.load()\n"
               "except TreeError as e:\n"
               "    sys.exit(str(e))\n",
               str(self.store.root)]
        busy = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        self.assertEqual(busy.returncode, 1)
        self.assertIn("Project is busy", busy.stderr)
        with self.store.project("other", create=True) as other:
            other.initialize("B")
        self.project.initialize("A")
        # Exiting a process without unwinding the context also releases its lock.
        crash = cmd[:]
        crash[2] = ("from pathlib import Path; import os, sys\n"
                    "from gaas_truth_tree.storage import Store\n"
                    "with Store(Path(sys.argv[1])).project('other'): os._exit(23)\n")
        gone = subprocess.run(crash, capture_output=True, text=True, timeout=10)
        self.assertEqual(gone.returncode, 23, gone.stderr)
        with self.store.project("other") as other:
            self.assertEqual(other.load()["project"]["track"], "B")


class CliTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        source = Path(__file__).resolve().parents[1] / "gaas_truth_tree"
        shutil.copytree(source, self.root / source.name, ignore=shutil.ignore_patterns("__pycache__"))

    def cli(self, *args, code=0, data=None, json_output=True):
        cmd = [sys.executable, "-m", "gaas_truth_tree"]
        if json_output:
            cmd.append("--json")
        run = subprocess.run([*cmd, *args], cwd=self.root, input=data, capture_output=True,
                             text=True, timeout=10)
        self.assertEqual(run.returncode, code, (run.stdout, run.stderr))
        return json.loads(run.stdout) if json_output else run

    def test_cli_project_lifecycle_and_fail_closed_dispatch(self):
        self.cli("status", "missing", code=2)
        self.cli("init", "alpha", "--track", "A")
        self.cli("init", "beta", "--track", "B")
        report = self.root / "exploration.md"
        report.write_text("# Local environment")
        self.cli("record", "alpha", "0", "agent_decisions", str(report))
        self.cli("record", "alpha", "1", "configuration", "-", data='{"status":"PASS"}')
        invalid = self.cli("checkpoint", "alpha", "1", code=3)
        self.assertEqual(invalid["result"]["status"], "BLOCKED")
        self.assertIn("Missing: alias, hosts, username", invalid["result"]["message"])
        blocked = self.cli("finalize", "alpha", code=3)
        self.assertEqual(blocked["result"]["status"], "BLOCKED")
        status = self.cli("status", "alpha")
        self.assertEqual(status["timeline"], blocked["timeline"])
        self.assertFalse(status["timeline"]["configuration_complete"])
        self.assertEqual(self.cli("status", "beta")["timeline"]["history"], [])
        self.assertIn("RECORDED", self.cli("status", "alpha", json_output=False).stdout)
        self.cli("record", "alpha", "1", "validation_results", "-", code=2, json_output=False)
        self.cli("checkpoint", "alpha", "1", "--status", "PASS", code=2, json_output=False)
        self.cli("checkpoint", "alpha", "0", code=2, json_output=False)
        self.cli("status", code=2, json_output=False)

    def test_cli_finalization_with_fixture_prerequisites_requires_real_inputs(self):
        store = Store(self.root / "truth_trees")
        with store.project("eligible", create=True) as project:
            project.initialize("A")
            for stage in ("1", "2-3", "4", "5"):
                record(project, stage, "configuration", CONFIG)
                if stage == "4":
                    record(project, stage, "manifest", MANIFEST)
                _checkpoint(project, stage, {stage: passes(stage)})
            self.assertEqual(project.load()["next_checkpoint"], "6")
        result = self.cli("finalize", "eligible", code=3)
        self.assertEqual(result["result"]["status"], "BLOCKED")
        self.assertEqual([test["status"] for test in result["result"]["tests"]],
                         ["PASS", "BLOCKED", "NOT_RUN", "BLOCKED"])
        self.assertFalse(result["timeline"]["configuration_complete"])


if __name__ == "__main__":
    unittest.main()
