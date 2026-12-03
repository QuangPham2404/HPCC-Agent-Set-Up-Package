"""Project-local storage and atomic publication of a timeline."""

import errno
import os
import stat
import tempfile
from contextlib import contextmanager
from pathlib import Path

from .model import (IntegrityError, InvalidInput, TreeError, check_project_id,
                    decode_json, digest, encode_json, make_timeline, timestamp)

if os.name == "nt":
    import msvcrt
else:
    import fcntl


def _plain_path(path, *, directory=False):
    """Reject inherited or local links and unexpected filesystem objects."""
    if path.resolve() != path:
        raise IntegrityError("Truth Tree paths cannot use symlinks or junctions.")
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return False
    expected = stat.S_ISDIR if directory else stat.S_ISREG
    if not expected(mode):
        raise IntegrityError("Unexpected filesystem object in Truth Tree.")
    return True


def _sync_directory(path):
    if os.name != "nt":
        fd = os.open(path, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def _directory(path):
    if not _plain_path(path, directory=True):
        # Windows Python 3.13+ gives mode 0o700 a creator-only ACL,
        # which can exclude the researcher when an agent uses another account.
        # Inherit the private workspace's ACL on Windows; keep Unix mode 0700.
        if os.name == "nt":
            path.mkdir(exist_ok=True)
        else:
            path.mkdir(mode=0o700, exist_ok=True)
        _plain_path(path, directory=True)
        _sync_directory(path.parent)


def _atomic_write(path, data):
    _plain_path(path)
    fd, temporary = tempfile.mkstemp(prefix=".pending-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        _sync_directory(path.parent)
    finally:
        Path(temporary).unlink(missing_ok=True)


@contextmanager
def _lock(path):
    _plain_path(path)
    with os.fdopen(os.open(path, os.O_RDWR | os.O_CREAT, 0o600), "r+b") as stream:
        try:
            if os.name == "nt":
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                raise TreeError("Project is busy. Retry after the active operation finishes.") from exc
            raise
        yield
        # Closing the handle releases the OS lock, including after process exit.


class Store:
    def __init__(self, root):
        self.root = Path(root).parent.resolve() / Path(root).name

    @contextmanager
    def project(self, project_id, *, create=False):
        check_project_id(project_id)
        root = self.root / f"TRUTH_TREE_{project_id}"
        if create:
            _directory(self.root)
            _directory(root)
        elif not _plain_path(root, directory=True):
            raise InvalidInput("Project does not exist. Initialize it first.")
        with _lock(root / ".lock"):
            yield Project(root, project_id)


class Project:
    def __init__(self, root, project_id):
        self.root = root
        self.project_id = project_id
        self.timeline_path = root / "timeline.json"

    def initialize(self, track):
        if track not in ("A", "B"):
            raise InvalidInput("Track must be A or B.")
        if _plain_path(self.timeline_path):
            timeline = self.load()
            if timeline["project"]["track"] != track:
                raise InvalidInput("Project ID already exists with a different track.")
            return timeline
        if any(path.name != ".lock" and not path.name.startswith(".pending-")
               for path in self.root.iterdir()):
            raise IntegrityError("Project contains existing data but has no timeline.")
        project = {"id": self.project_id, "track": track, "created_at": timestamp()}
        return self._save(project, [])

    def load(self):
        if not _plain_path(self.timeline_path):
            raise IntegrityError("Project has no committed timeline. Check initialization.")
        try:
            stored = decode_json(self.timeline_path.read_bytes())
            project = stored["project"]
            history = stored["history"]
            if (type(stored["schema_version"]) is not int or stored["schema_version"] != 1
                    or project["id"] != self.project_id or project["track"] not in ("A", "B")
                    or not isinstance(project["created_at"], str) or not isinstance(history, list)):
                raise ValueError("Invalid project or schema")
            expected = make_timeline(project, history)
            if encode_json(expected) != encode_json(stored):
                raise ValueError("Timeline summary disagrees with history")
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError) as exc:
            raise IntegrityError("Invalid timeline data, schema or project identity.") from exc
        for event in history:
            self.read_document(event)
        return stored

    def read_document(self, event):
        path = self.root / event["path"]
        if not _plain_path(path):
            raise IntegrityError(f"Missing document {event['path']}.")
        data = path.read_bytes()
        if digest(data) != event["sha256"]:
            raise IntegrityError(f"Document content changed at {event['path']}.")
        return data

    def append(self, timeline, event, data):
        history = [*timeline["history"], event]
        # Validate the next timeline before performing any writes.
        updated = make_timeline(timeline["project"], history)
        path = self.root / event["path"]
        _directory(path.parent.parent)
        _directory(path.parent)
        if _plain_path(path):
            self.read_document(event)  # Reuse a matching orphan from an interrupted write.
        else:
            _atomic_write(path, data)
        _atomic_write(self.timeline_path, encode_json(updated))
        return updated

    def _save(self, project, history):
        timeline = make_timeline(project, history)
        _atomic_write(self.timeline_path, encode_json(timeline))
        return timeline
