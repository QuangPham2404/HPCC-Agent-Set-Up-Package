"""Shared input validation and bounded, read-only process execution."""

import os
import re
import subprocess
from pathlib import Path, PurePosixPath

from ..model import CheckResult


class ProbeError(Exception):
    def __init__(self, status, message, evidence=None):
        self.result = CheckResult(status, message, evidence)


def passed(message, **evidence):
    return CheckResult("PASS", message, evidence or None)


def fail(message, **evidence):
    return CheckResult("FAIL", message, evidence or None)


def blocked(message):
    raise ProbeError("BLOCKED", message)


def failure(message, **evidence):
    raise ProbeError("FAIL", message, evidence or None)


def evaluate(checks):
    results = {}
    for key, check in checks:
        try:
            results[key] = check()
        except ProbeError as exc:
            results[key] = exc.result
    return results


def fields(inputs, stage, kind, required):
    value = inputs.get(stage, {}).get(kind, {})
    missing = required - value.keys()
    extra = value.keys() - required
    if missing or extra:
        message = f"Record the documented Stage {stage} {kind} fields."
        if missing:
            message += " Missing: " + ", ".join(sorted(missing)) + "."
        blocked(message)
    return value


def matches(value, pattern, field):
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        blocked(f"Supply a valid {field}.")
    return value


def string(value, field):
    if (not isinstance(value, str) or not value.strip() or len(value) > 1024
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 or 0xD800 <= ord(char) <= 0xDFFF
                   for char in value)):
        blocked(f"Supply a valid {field}.")
    return value


OID = r"(?:[0-9a-f]{40}|[0-9a-f]{64})"
HOST = r"[A-Za-z0-9][A-Za-z0-9._-]{0,252}"


def local_path(value, field):
    path = Path(string(value, field))
    if not path.is_absolute() or ".." in path.parts:
        blocked(f"Supply an absolute {field} without traversal.")
    return path


def remote_path(value, field):
    value = string(value, field)
    path = PurePosixPath(value)
    if not path.is_absolute() or path.as_posix() != value or ".." in path.parts or value.startswith("//"):
        blocked(f"Supply a canonical absolute POSIX {field}.")
    return path


def command(argv, *, env=None, timeout=18):
    try:
        result = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True,
                                check=False, env=env, timeout=timeout)
    except FileNotFoundError as exc:
        raise ProbeError("BLOCKED", f"Install or locate the {argv[0]} client in the local runtime.") from exc
    except subprocess.TimeoutExpired as exc:
        raise ProbeError("BLOCKED", f"The {argv[0]} probe timed out. Check connectivity or access.",
                         {"reason": "timeout"}) from exc
    except OSError as exc:
        raise ProbeError("ERROR", f"The local runtime could not start the {argv[0]} client.") from exc
    if len(result.stdout) > 16 * 1024 * 1024:
        raise ProbeError("BLOCKED", "Probe output exceeded the supported inventory size.")
    return result


def local_git_env():
    return {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
