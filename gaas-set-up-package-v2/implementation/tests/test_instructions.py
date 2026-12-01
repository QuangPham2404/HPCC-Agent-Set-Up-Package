"""Step 3 instruction-contract checks.

These tests verify that the shipped onboarding documents and the persistent
policy template stay consistent with the implemented software: the template
must satisfy the instruction linter once personalized, documented CLI
examples must match the real parser, and the runtime documents must stay
self-contained. They are instruction-contract verification, not
agent-driven onboarding tests.
"""

import io
import json
import re
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from gaas_truth_tree import __main__ as cli
from gaas_truth_tree.model import SUITES, decode_json
from gaas_truth_tree.validators import instructions

from test_validators import ProjectFixture

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = PACKAGE_ROOT / instructions.FILE_NAME
RUNTIME_DOCS = ("README.md", "AGENTS.md", "user_guide.md",
                "gaas_agent_instructions.md", "SOFTWARE_REFERENCE.md", "VALIDATION.md")
CLI_PATTERN = re.compile(r"python3 -m gaas_truth_tree((?: [^\n\\]*)*)")
CONFIG_FIELDS = {
    "runtime", "local_root", "ssh_alias", "gaas_username", "gaas_hosts",
    "gaas_root", "gaas_paths", "sync_method", "remote_name", "remote_url",
    "branch_ref", "target_revision", "pbs_account", "pbs_queue"}


def template_block():
    lines = TEMPLATE.read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line == "```gaas-config")
    close = next(i for i in range(start + 1, len(lines)) if lines[i] == "```")
    return lines, start, close, decode_json("\n".join(lines[start + 1:close]).encode())


class TemplateContractTest(unittest.TestCase):
    def test_canonical_policy_block_is_verbatim(self):
        lines = TEMPLATE.read_text(encoding="utf-8").splitlines()
        visible = list(instructions._visible(lines))
        starts = [i for i, line in visible if line == instructions.POLICY_START]
        ends = [i for i, line in visible if line == instructions.POLICY_END]
        self.assertEqual([len(starts), len(ends)], [1, 1])
        self.assertEqual(lines[starts[0] + 1:ends[0]], instructions.POLICY.splitlines())

    def test_manual_discovery_marker_is_present_once(self):
        visible = list(instructions._visible(TEMPLATE.read_text(encoding="utf-8").splitlines()))
        self.assertEqual(sum(1 for _, line in visible if line == instructions.MANUAL_READ), 1)

    def test_template_config_block_is_an_unpersonalized_contract(self):
        lines, start, close, values = template_block()
        self.assertLess(close - start, 40)
        self.assertEqual(values["sync_method"], "shared-git")
        self.assertIsInstance(values["gaas_paths"], list)
        # The shipped template must be recognizably unpersonalized: the
        # linter's placeholder detection flags at least one shipped value.
        self.assertTrue(instructions._placeholder(values))
        for name in ("pbs_execution_dir", "pbs_job_script"):
            self.assertNotIn(name, values)


class RuntimeDocsTest(unittest.TestCase):
    def test_runtime_documents_exist(self):
        for name in RUNTIME_DOCS:
            with self.subTest(name=name):
                path = PACKAGE_ROOT / name
                self.assertTrue(path.is_file(), name)
                self.assertTrue(0 < path.stat().st_size < 512 * 1024)

    def test_document_links_stay_inside_the_package(self):
        pattern = re.compile(r"\]\(([^)\s]+)\)")
        for name in RUNTIME_DOCS:
            text = (PACKAGE_ROOT / name).read_text(encoding="utf-8")
            targets = [target for target in pattern.findall(text)
                       if not target.startswith(("http://", "https://", "mailto:", "#"))]
            # The installed template must not link package files: it is copied
            # into the research project, where they do not exist.
            if name != instructions.FILE_NAME:
                self.assertGreater(len(targets), 0, name)
            for target in targets:
                with self.subTest(name=name, target=target):
                    relative = target.split("#", 1)[0]
                    self.assertFalse(relative.startswith("/"), target)
                    self.assertNotIn("..", relative.split("/"), target)
                    resolved = (PACKAGE_ROOT / relative).resolve()
                    self.assertTrue(resolved.is_relative_to(PACKAGE_ROOT), target)
                    self.assertTrue(resolved.exists(), target)

    def test_documented_cli_examples_match_the_real_parser(self):
        parser = cli._parser()
        examples = set()
        for name in RUNTIME_DOCS:
            for match in CLI_PATTERN.finditer((PACKAGE_ROOT / name).read_text(encoding="utf-8")):
                args = match.group(1).strip()
                if args:
                    examples.add(args)
        self.assertGreaterEqual(len(examples), 12)
        checked = 0
        for args in sorted(examples):
            argv = args.split()
            if "--help" in argv or any("<" in token or ">" in token for token in argv):
                continue
            with self.subTest(args=args):
                try:
                    parser.parse_args(argv)
                except SystemExit:
                    self.fail(f"Documented command is not valid: {args}")
            checked += 1
        self.assertGreaterEqual(checked, 10)


class TemplatePersonalizationTest(ProjectFixture):
    def test_template_fields_match_the_linter_contract(self):
        expected = instructions.expected_configuration(self.inputs)
        lines, start, close, shipped = template_block()
        self.assertEqual(set(shipped), set(expected))
        self.assertEqual(set(shipped), CONFIG_FIELDS)

    def test_personalized_template_passes_the_instruction_suite(self):
        # setUp installed the personalized shipped template.
        self.assertEqual(self.installed.read_text(encoding="utf-8")
                         .count("```gaas-config"), 1)
        results = instructions.validate({}, self.inputs)
        self.assertEqual({test: result.status for test, result in results.items()},
                         dict.fromkeys(SUITES["5"], "PASS"))

    def test_personalized_template_passes_production_dispatch(self):
        # setUp installed the personalized shipped template; run the real
        # Stage 5 checkpoint through the production CLI dispatch.
        cli_root = self.root / "setup"
        cli_root.mkdir()
        with patch.object(cli, "PACKAGE_ROOT", cli_root):
            def run(*args, code=0):
                stdout = io.StringIO()
                with redirect_stdout(stdout):
                    observed = cli.main(["--json", *args])
                value = json.loads(stdout.getvalue())
                self.assertEqual(observed, code, value)
                return value["timeline"]

            run("init", "fixture", "--track", "A")
            source = self.root / "input.json"
            for stage, documents in self.inputs.items():
                for kind, value in documents.items():
                    source.write_text(json.dumps(value))
                    run("record", "fixture", stage, kind, str(source))
            for stage in ("1", "2-3", "4"):
                stamp = next(s for s in run("checkpoint", "fixture", stage)["stages"]
                             if s["stage"] == stage)
                self.assertEqual(stamp["status"], "PASS", stage)
            stamp = next(s for s in run("checkpoint", "fixture", "5")["stages"]
                         if s["stage"] == "5")
            self.assertEqual(stamp["status"], "PASS")
            self.assertEqual([test["status"] for test in stamp["tests"]],
                             ["PASS"] * len(SUITES["5"]))


if __name__ == "__main__":
    unittest.main()
