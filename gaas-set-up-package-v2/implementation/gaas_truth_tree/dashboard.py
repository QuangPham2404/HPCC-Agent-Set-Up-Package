"""Optional read-only localhost dashboard for inspecting Truth Tree projects.

The dashboard renders the timelines produced by the gaas_truth_tree CLI. It
never writes project records: every view is produced through the standard
storage interface (``Store``/``Project``), which validates integrity and
takes the usual project lock. The server binds to 127.0.0.1 only.

Launch from the setup package folder:

    python3 -m gaas_truth_tree.dashboard [--port PORT] [--no-open]
"""

import argparse
import sys
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from .model import (IntegrityError, InvalidInput, TreeError, check_project_id,
                    encode_json)
from .storage import Store

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
PAGE = Path(__file__).with_name("dashboard.html")
PREFIX = "TRUTH_TREE_"
CONTENT_TYPES = {".json": "application/json; charset=utf-8",
                 ".md": "text/markdown; charset=utf-8"}


class ApiError(Exception):
    """A structured dashboard error response."""

    def __init__(self, status, message, **details):
        super().__init__(message)
        self.status = status
        self.payload = {"error": message, **details}


def _load(store, project_id):
    """Load a timeline through the standard locking, integrity-checked path."""
    try:
        check_project_id(project_id)
    except InvalidInput as exc:
        raise ApiError(HTTPStatus.NOT_FOUND, str(exc)) from exc
    try:
        with store.project(project_id) as project:
            return project.load()
    except InvalidInput as exc:
        raise ApiError(HTTPStatus.NOT_FOUND, str(exc)) from exc
    except IntegrityError as exc:
        raise ApiError(HTTPStatus.INTERNAL_SERVER_ERROR, str(exc), invalid=True) from exc
    except TreeError as exc:
        # A plain TreeError from storage is the nonblocking-lock refusal.
        raise ApiError(HTTPStatus.SERVICE_UNAVAILABLE, str(exc), busy=True) from exc
    except OSError as exc:
        raise ApiError(HTTPStatus.INTERNAL_SERVER_ERROR,
                       f"Local filesystem operation failed: {exc}") from exc


def summarize(store, project_id):
    """A small project summary for the project list, tolerating failures."""
    try:
        timeline = _load(store, project_id)
    except ApiError as exc:
        return {"id": project_id, "available": False,
                "error": exc.payload["error"], **exc.payload}
    return {"id": project_id, "available": True,
            "track": timeline["project"]["track"],
            "created_at": timeline["project"]["created_at"],
            "configuration_complete": timeline["configuration_complete"],
            "manual_verification": timeline["manual_verification"],
            "next_checkpoint": timeline["next_checkpoint"],
            "stages": {stamp["stage"]: stamp["status"] for stamp in timeline["stages"]}}


def list_projects(store):
    if not store.root.is_dir():
        return []
    projects = []
    for child in sorted(store.root.iterdir()):
        if not child.name.startswith(PREFIX):
            continue
        project_id = child.name[len(PREFIX):]
        try:
            check_project_id(project_id)
        except InvalidInput:
            continue
        projects.append(summarize(store, project_id))
    return projects


def read_document(store, project_id, relative):
    """Serve a linked document, but only one recorded in the timeline."""
    timeline = _load(store, project_id)
    event = next((item for item in timeline["history"] if item["path"] == relative), None)
    if event is None:
        raise ApiError(HTTPStatus.NOT_FOUND, "Not a recorded document.")
    try:
        with store.project(project_id) as project:
            data = project.read_document(event)
    except InvalidInput as exc:
        raise ApiError(HTTPStatus.NOT_FOUND, str(exc)) from exc
    except (IntegrityError, OSError) as exc:
        raise ApiError(HTTPStatus.INTERNAL_SERVER_ERROR, str(exc), invalid=True) from exc
    content_type = CONTENT_TYPES.get(Path(relative).suffix, "application/octet-stream")
    return data, content_type


class DashboardHandler(BaseHTTPRequestHandler):
    server_version = "GAASDashboard/1.0"

    def log_message(self, format, *args):
        # Polling every few seconds would flood the console; stay quiet.
        return

    def do_GET(self):
        try:
            self._route()
        except ApiError as exc:
            self._send_json(exc.status, exc.payload)
        except Exception as exc:  # Defensive: never drop the connection.
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR,
                            {"error": f"Dashboard request failed: {exc}"})

    def _route(self):
        parsed = urlparse(self.path)
        segments = parsed.path.split("/")
        store = self.server.store
        if parsed.path in ("/", "/index.html"):
            self._send_page()
        elif parsed.path == "/api/projects":
            self._send_json(HTTPStatus.OK, {"projects": list_projects(store)})
        elif len(segments) == 4 and segments[1:3] == ["api", "project"]:
            self._send_json(HTTPStatus.OK, _load(store, unquote(segments[3])))
        elif len(segments) == 5 and segments[1:3] == ["api", "project"] \
                and segments[4] == "document":
            query = parse_qs(parsed.query)
            relative = query.get("path", [None])[0]
            if not relative:
                raise ApiError(HTTPStatus.NOT_FOUND, "Not a recorded document.")
            data, content_type = read_document(store, unquote(segments[3]), relative)
            self._send_bytes(HTTPStatus.OK, content_type, data)
        else:
            raise ApiError(HTTPStatus.NOT_FOUND, "Unknown dashboard route.")

    def _send_page(self):
        try:
            data = PAGE.read_bytes()
        except OSError as exc:
            raise ApiError(HTTPStatus.INTERNAL_SERVER_ERROR,
                           f"Dashboard page is missing: {exc}") from exc
        self._send_bytes(HTTPStatus.OK, "text/html; charset=utf-8", data)

    def _send_json(self, status, payload):
        self._send_bytes(status, "application/json; charset=utf-8", encode_json(payload))

    def _send_bytes(self, status, content_type, data):
        self.send_response(int(status))
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)


class DashboardServer(ThreadingHTTPServer):
    """A localhost-only, read-only view over one truth_trees directory."""

    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, root, port=0):
        self.root = Path(root)
        self.store = Store(self.root)
        super().__init__(("127.0.0.1", port), DashboardHandler)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="python3 -m gaas_truth_tree.dashboard",
        description="Read-only localhost dashboard for GAAS Truth Tree projects.")
    parser.add_argument("--port", type=int, default=8765,
                        help="local port to listen on (default: 8765)")
    parser.add_argument("--no-open", action="store_true",
                        help="do not open the dashboard in a browser")
    args = parser.parse_args(argv)
    try:
        server = DashboardServer(PACKAGE_ROOT / "truth_trees", port=args.port)
    except OSError as exc:
        print(f"Could not start the dashboard on port {args.port}: {exc}. "
              "Try another --port.", file=sys.stderr)
        return 2
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"GAAS Truth Tree dashboard: {url}")
    print("Read-only localhost view of truth_trees/. Press Ctrl+C to stop.")
    if not args.no_open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nDashboard stopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
