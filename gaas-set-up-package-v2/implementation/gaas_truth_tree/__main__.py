"""Portable command-line interface for local Truth Trees."""

import argparse
import sys
from dataclasses import asdict
from pathlib import Path

from .model import RECORD_KINDS, STAGES, SUITES, InvalidInput, TreeError, encode_json
from .service import checkpoint, preflight, record
from .storage import Store


EXIT = {"PASS": 0, "FAIL": 1, "BLOCKED": 3, "NOT_RUN": 4, "ERROR": 5}
PACKAGE_ROOT = Path(__file__).resolve().parents[1]


def _parser():
    parser = argparse.ArgumentParser(prog="python -m gaas_truth_tree",
                                     description="Manage local project Truth Trees.")
    parser.add_argument("--json", action="store_true", help="emit a JSON result")
    commands = parser.add_subparsers(dest="command", required=True)
    descriptions = {
        "init": "initialize or reopen a project",
        "status": "inspect stage stamps and document paths",
        "record": "submit a report or structured input",
        "checkpoint": "run a stage checkpoint",
        "finalize": "run finalization",
        "preflight": "check local publication scope without certifying a stage",
    }
    for command, description in descriptions.items():
        sub = commands.add_parser(command, help=description)
        sub.add_argument("project", help="explicit stable project ID")
        if command == "init":
            sub.add_argument("--track", required=True, choices=("A", "B"))
        if command == "record":
            sub.add_argument("stage", choices=STAGES)
            sub.add_argument("kind", choices=RECORD_KINDS)
            sub.add_argument("file", help="UTF-8 input file or - for stdin")
        if command == "checkpoint":
            sub.add_argument("stage", choices=tuple(SUITES)[:-1])
    return parser


def _print_status(root, timeline, result):
    project = timeline["project"]
    print(f'{project["id"]} (track {project["track"]}) — {root}')
    stamps = [result] if result else timeline["stages"]
    for stamp in stamps:
        print(f'{stamp["stage"]} {stamp["name"]} [{stamp["status"]}] {stamp["message"]}')
        for test in stamp["tests"]:
            print(f'  {test["id"]} [{test["status"]}] {test["message"]}')
        for kind, document in stamp["documents"].items():
            print(f'  {kind} ({document["origin"]}) {document["path"]}')
    if timeline["configuration_complete"]:
        print("Configuration complete. Manual verification pending.")
    else:
        print(f'Next checkpoint {timeline["next_checkpoint"]}')


def main(argv=None):
    args = _parser().parse_args(argv)
    result = None
    preview = None
    try:
        store = Store(PACKAGE_ROOT / "truth_trees")
        with store.project(args.project, create=args.command == "init") as project:
            root = str(project.root)
            if args.command == "init":
                timeline = project.initialize(args.track)
            elif args.command == "status":
                timeline = project.load()
            elif args.command == "record":
                data = sys.stdin.buffer.read() if args.file == "-" else Path(args.file).read_bytes()
                timeline = record(project, args.stage, args.kind, data)
            elif args.command == "preflight":
                preview = preflight(project)
            else:
                stage = "6" if args.command == "finalize" else args.stage
                timeline = checkpoint(project, stage)
                result = next(stamp for stamp in timeline["stages"] if stamp["stage"] == stage)
    except (TreeError, OSError, RuntimeError) as exc:
        code = 2 if isinstance(exc, InvalidInput) else 5
        message = str(exc) if isinstance(exc, TreeError) else "Local filesystem operation failed."
        if args.json:
            print(encode_json({"error": message, "exit_code": code}).decode(), end="")
        else:
            print(message, file=sys.stderr)
        return code

    if preview:
        if args.json:
            print(encode_json({"root": root, "preflight": asdict(preview)}).decode(), end="")
        else:
            print(f"Publication preflight [{preview.status}] {preview.message}")
            print("Researcher authorization is required before publication.")
        return EXIT[preview.status]
    if args.json:
        print(encode_json({"root": root, "timeline": timeline, "result": result}).decode(), end="")
    else:
        _print_status(root, timeline, result)
    return EXIT[result["status"]] if result else 0


if __name__ == "__main__":
    sys.exit(main())
