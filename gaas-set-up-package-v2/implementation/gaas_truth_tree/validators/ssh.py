"""Fresh OpenSSH public-key authentication and approved GAAS identity."""

import re
import shlex

from ..model import SUITES
from .common import HOST, ProbeError, blocked, command, fail, failure, fields, matches, passed

SSH_OPTIONS = (
    "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
    "-o", "ControlMaster=no", "-o", "ControlPath=none", "-o", "ControlPersist=no",
    "-o", "PreferredAuthentications=publickey", "-o", "PubkeyAuthentication=yes",
    "-o", "PasswordAuthentication=no", "-o", "KbdInteractiveAuthentication=no",
    "-o", "NumberOfPasswordPrompts=0", "-o", "ConnectTimeout=6",
    "-o", "ConnectionAttempts=1", "-o", "ClearAllForwardings=yes",
    "-o", "ForwardAgent=no", "-o", "ForwardX11=no", "-o", "PermitLocalCommand=no",
    "-o", "RemoteCommand=none", "-o", "UpdateHostKeys=no",
)
PROBE = "printf '%s\\n' GAAS_PROBE_BEGIN && id -un && hostname -f && printf '%s\\n' GAAS_PROBE_OK"


def config(inputs):
    data = fields(inputs, "1", "configuration", {"alias", "username", "hosts"})
    alias = matches(data["alias"], HOST, "OpenSSH alias")
    user = matches(data["username"], r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}", "GAAS username")
    if not isinstance(data["hosts"], list) or not 1 <= len(data["hosts"]) <= 32:
        blocked("Supply 1–32 GAAS hostnames confirmed by the researcher or site.")
    hosts = tuple(sorted({matches(host, HOST, "approved GAAS hostname").lower()
                          for host in data["hosts"]}))
    return alias, user, hosts


def _invoke(alias, script, *, auth_evidence=False):
    logging = ("-o", "LogLevel=VERBOSE") if auth_evidence else ()
    return command(("ssh", "-n", "-T", *SSH_OPTIONS, *logging, "--", alias, script))


def validate(project, inputs):
    ids = SUITES["1"]
    try:
        alias, user, hosts = config(inputs)
        result = _invoke(alias, PROBE, auth_evidence=True)
    except ProbeError as exc:
        return {ids[0]: exc.result}
    if result.returncode == 255:
        return {ids[0]: fail("SSH connection failed. Check the alias, host trust, VPN and approved key.",
                            exit_code=255)}
    # Inspect the client's authentication method in memory. Never preserve the
    # diagnostic stream, which can include private host or key identifiers.
    methods = re.findall(rb'^Authenticated to .+ using "([a-z-]+)"\.\s*$',
                         result.stderr, re.MULTILINE)
    if result.returncode < 0 or methods != [b"publickey"]:
        return {ids[0]: fail("OpenSSH did not confirm fresh public-key authentication.",
                            public_key_confirmed=False)}
    probe = result.stdout.splitlines()
    framed = len(probe) == 4 and probe[0] == b"GAAS_PROBE_BEGIN" and probe[3] == b"GAAS_PROBE_OK"
    outcomes = {ids[0]: passed("A fresh public-key SSH session authenticated.", method="publickey")}
    if framed:
        match_user = probe[1] == user.encode()
        match_host = probe[2].lower() in {host.encode() for host in hosts}
        evidence = {"account_matches": match_user, "host_matches": match_host}
        outcomes[ids[1]] = (passed("Remote account and hostname match the approved identities.", **evidence)
                            if match_user and match_host else
                            fail("Remote account or hostname differs. Check the alias and approved identities.",
                                 **evidence))
    outcomes[ids[2]] = (passed("The harmless remote command returned the expected sentinel.", exit_code=0)
                        if result.returncode == 0 and framed else
                        fail("The remote login did not return a clean probe response. Check the remote shell.",
                             exit_code=result.returncode, sentinel_present=framed))
    return outcomes


def on_gaas(inputs, script):
    alias, user, hosts = config(inputs)
    alternatives = "|".join(shlex.quote(host) for host in hosts)
    guard = (
        f'test "$(id -un)" = {shlex.quote(user)} || exit 78; '
        'host=$(hostname -f | tr "[:upper:]" "[:lower:]"); '
        f'case "$host" in {alternatives}) ;; *) exit 78 ;; esac; '
    )
    result = _invoke(alias, guard + script)
    if result.returncode == 78:
        failure("Remote identity changed. Check the approved GAAS account and hostname.")
    if result.returncode == 255:
        failure("Cannot reach GAAS with the approved SSH alias. Recheck connectivity and key access.",
                exit_code=255)
    return result
