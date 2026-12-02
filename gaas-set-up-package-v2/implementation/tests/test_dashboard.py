"""Dashboard checks against representative Truth Tree fixtures.

The fixtures cover successful, failed, stale and revalidation states, plus
busy, corrupt and missing records. Every test goes through the real HTTP
server and verifies that the dashboard only reads the underlying records.
"""

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from gaas_truth_tree.dashboard import DashboardServer
from gaas_truth_tree.model import SUITES, digest
from gaas_truth_tree.service import CheckResult, _checkpoint, record
from gaas_truth_tree.storage import Store

CONFIG = b'{"alias":"fixture-host","user":"fixture-user"}'
MANIFEST = b'{"include":["fixture.py"]}'


def passes(stage):
    def validator(identity, inputs):
        return {test_id: CheckResult("PASS", "Fixture verified outcome.",
                                     {"fixture": test_id})
                for test_id in SUITES[stage]}
    return validator


def drifted(stage, failing):
    return CheckResult(
        "FAIL", f"Rechecks did not pass. Failing tests: {', '.join(failing)}.",
        {"subtests": {}, "revalidate_stage": stage,
         "failing_tests": [{"id": test, "status": "FAIL", "message": f"{test} drifted."}
                           for test in failing]})


class DashboardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name) / "truth_trees"
        cls.store = Store(cls.root)
        with cls.store.project("alpha", create=True) as project:
            project.initialize("A")
            for stage in ("1", "2-3", "4", "5"):
                record(project, stage, "configuration", CONFIG)
                if stage == "4":
                    record(project, stage, "manifest", MANIFEST)
                _checkpoint(project, stage, {stage: passes(stage)})
            _checkpoint(project, "6", {"6": passes("6")})
        with cls.store.project("beta", create=True) as project:
            project.initialize("B")
            record(project, "0", "agent_decisions", b"# Exploration notes")
            record(project, "1", "configuration", CONFIG)
            _checkpoint(project, "1", {"1": lambda *args: {
                "SSH-01": CheckResult("PASS", "Fixture connection."),
                "SSH-02": CheckResult("FAIL", "Fixture identity mismatch.")}})
        with cls.store.project("gamma", create=True) as project:
            project.initialize("A")
            for stage in ("1", "2-3", "4", "5"):
                record(project, stage, "configuration", CONFIG)
                if stage == "4":
                    record(project, stage, "manifest", MANIFEST)
                _checkpoint(project, stage, {stage: passes(stage)})
            _checkpoint(project, "6", {"6": passes("6")})
            record(project, "4", "manifest", b'{"include":["changed.py"]}')
        with cls.store.project("delta", create=True) as project:
            project.initialize("B")
            for stage in ("1", "2-3", "4", "5"):
                record(project, stage, "configuration", CONFIG)
                if stage == "4":
                    record(project, stage, "manifest", MANIFEST)
                _checkpoint(project, stage, {stage: passes(stage)})
            _checkpoint(project, "6", {"6": lambda *args: {
                **passes("6")(*args), "FINAL-02": drifted("1", ["SSH-02"])}})
        broken = cls.root / "TRUTH_TREE_broken"
        broken.mkdir(parents=True)
        (broken / "timeline.json").write_bytes(b"{")
        cls.server = DashboardServer(cls.root)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls.temp.cleanup()

    def fetch(self, path):
        try:
            with urllib.request.urlopen(self.base + path, timeout=10) as response:
                return response.status, dict(response.headers), response.read()
        except urllib.error.HTTPError as exc:
            return exc.code, dict(exc.headers), exc.read()

    def fetch_json(self, path):
        status, headers, body = self.fetch(path)
        return status, json.loads(body)

    def stage(self, timeline, stage):
        return next(stamp for stamp in timeline["stages"] if stamp["stage"] == stage)

    def test_server_binds_to_localhost_only(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")

    def test_root_page_is_served(self):
        status, headers, body = self.fetch("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["Content-Type"])
        self.assertIn(b"GAAS Truth Tree", body)
        self.assertEqual(headers["Cache-Control"], "no-store")

    def test_project_listing_covers_every_representative_state(self):
        status, payload = self.fetch_json("/api/projects")
        self.assertEqual(status, 200)
        summaries = {entry["id"]: entry for entry in payload["projects"]}
        self.assertEqual(set(summaries), {"alpha", "beta", "gamma", "delta", "broken"})
        self.assertTrue(summaries["alpha"]["available"])
        self.assertTrue(summaries["alpha"]["configuration_complete"])
        self.assertEqual(summaries["alpha"]["next_checkpoint"], None)
        self.assertTrue(summaries["beta"]["available"])
        self.assertEqual(summaries["beta"]["stages"]["1"], "FAIL")
        self.assertEqual(summaries["gamma"]["stages"]["4"], "STALE")
        self.assertFalse(summaries["gamma"]["configuration_complete"])
        self.assertEqual(summaries["delta"]["stages"]["1"], "REVALIDATE")
        self.assertEqual(summaries["delta"]["stages"]["5"], "STALE")
        self.assertEqual(summaries["delta"]["next_checkpoint"], "1")
        self.assertFalse(summaries["broken"]["available"])
        self.assertIn("timeline", summaries["broken"]["error"])

    def test_project_payload_equals_the_authoritative_timeline(self):
        with self.store.project("delta") as project:
            stored = project.load()
        status, payload = self.fetch_json("/api/project/delta")
        self.assertEqual(status, 200)
        self.assertEqual(payload, stored)
        self.assertEqual(self.stage(payload, "1")["status"], "REVALIDATE")
        self.assertIn("FINAL-02", self.stage(payload, "1")["message"])
        self.assertEqual(payload["history"][-1]["revalidation"],
                         [{"stage": "1", "test": "FINAL-02", "failing_tests": ["SSH-02"]}])
        status, _ = self.fetch_json("/api/project/alpha")
        self.assertEqual(status, 200)

    def test_documents_are_served_only_when_recorded(self):
        with self.store.project("alpha") as project:
            timeline = project.load()
            event = timeline["history"][0]
            expected = (project.root / event["path"]).read_bytes()
        status, headers, body = self.fetch(
            f"/api/project/alpha/document?path={urllib.parse.quote(event['path'])}")
        self.assertEqual(status, 200)
        self.assertEqual(body, expected)
        self.assertIn("application/json", headers["Content-Type"])
        evidence = next(item for item in timeline["history"] if item["kind"] == "validation_results")
        status, headers, body = self.fetch(
            f"/api/project/alpha/document?path={urllib.parse.quote(evidence['path'])}")
        self.assertEqual(status, 200)
        self.assertIn("application/json", headers["Content-Type"])
        for path in ("docs/configuration/unrecorded.json", "docs/../../secret.txt",
                     "/etc/passwd", "../alpha/timeline.json"):
            status, payload = self.fetch_json(
                f"/api/project/alpha/document?path={urllib.parse.quote(path, safe='')}")
            self.assertEqual(status, 404, path)
            self.assertIn("Not a recorded document", payload["error"])
        status, _ = self.fetch_json("/api/project/alpha/document")
        self.assertEqual(status, 404)

    def test_unknown_projects_and_routes_are_rejected(self):
        for path in ("/api/project/missing", "/api/project/BAD_ID",
                     "/api/project/alpha/other", "/api/unknown", "/api/project/"):
            status, payload = self.fetch_json(path)
            self.assertEqual(status, 404, path)
            self.assertIn("error", payload)

    def test_busy_project_is_temporarily_unavailable(self):
        with self.store.project("alpha"):  # Hold the project lock.
            status, payload = self.fetch_json("/api/project/alpha")
            self.assertEqual(status, 503)
            self.assertTrue(payload["busy"])
            status, listing = self.fetch_json("/api/projects")
            alpha = next(entry for entry in listing["projects"] if entry["id"] == "alpha")
            self.assertFalse(alpha["available"])
            self.assertTrue(alpha["busy"])
        status, payload = self.fetch_json("/api/project/alpha")
        self.assertEqual(status, 200)
        self.assertTrue(payload["configuration_complete"])

    def test_corrupt_record_reports_its_error(self):
        status, payload = self.fetch_json("/api/project/broken")
        self.assertEqual(status, 500)
        self.assertTrue(payload["invalid"])
        self.assertIn("timeline", payload["error"].lower())

    def test_dashboard_requests_never_modify_records(self):
        with self.store.project("alpha") as project:
            project.load()
        project_root = self.root / "TRUTH_TREE_alpha"

        def snapshot():
            return {str(path.relative_to(project_root)): digest(path.read_bytes())
                    for path in sorted(project_root.rglob("*"))
                    if path.is_file() and path.name != ".lock"}
        _, timeline = self.fetch_json("/api/project/alpha")
        before = snapshot()
        for path in ("/api/projects", "/api/project/alpha", "/", "/api/project/missing",
                     "/api/project/broken",
                     f"/api/project/alpha/document?path={urllib.parse.quote(timeline['history'][0]['path'])}"):
            self.fetch(path)
        self.assertEqual(snapshot(), before)


class DashboardPageTest(unittest.TestCase):
    """Static guards for the dashboard page contract."""

    def test_hidden_viewer_rule_wins_over_flex(self):
        page = (Path(__file__).resolve().parents[1] / "gaas_truth_tree"
                / "dashboard.html").read_text(encoding="utf-8")
        self.assertIn('<div id="viewer" hidden>', page)
        self.assertRegex(page, r"#viewer\[hidden\]\s*\{\s*display:\s*none;?\s*\}")
        self.assertRegex(page, r"#viewer\s*\{[^}]*display:\s*flex")


if __name__ == "__main__":
    unittest.main()
