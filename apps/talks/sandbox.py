"""Run document tools in a sandbox. There is deliberately no unsandboxed fallback.

`settings.SANDBOX` selects the isolation:

- "bwrap" (default): bubblewrap. The tool sees the system directories read-only and one
  writable work directory at /work; no network, no application data.
- "landlock": Landlock plus seccomp (see jail.py) for hosts without user namespaces.

Both pass an empty environment and apply resource limits with prlimit.
"""

import os
import re
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

from django.conf import settings

BWRAP = "/usr/bin/bwrap"
PRLIMIT = "/usr/bin/prlimit"
WORK = "/work"
JAIL = str(Path(__file__).with_name("jail.py"))
MAX_STDOUT_BYTES = 64 * 1024
MiB = 1024 * 1024


class SandboxError(Exception):
    """A tool failed inside the sandbox."""


class SandboxUnavailable(SandboxError):
    """The isolation itself cannot be established."""


class SandboxTimeout(SandboxError):
    pass


def _limits(argv, cpu: int, memory: int, file_size: int) -> list[str]:
    return [
        PRLIMIT,
        f"--cpu={cpu}",
        f"--as={memory}",
        f"--fsize={file_size}",
        "--core=0",
        "--",
        *argv,
    ]


def _bwrap(command, workdir: Path, read: tuple[str, ...]) -> list[str]:
    return [
        BWRAP,
        "--unshare-all",
        "--unshare-user",
        "--disable-userns",
        "--die-with-parent",
        "--new-session",
        "--cap-drop", "ALL",
        "--clearenv",
        "--setenv", "PATH", "/usr/bin",
        "--setenv", "HOME", WORK,
        "--setenv", "LANG", "C.UTF-8",
        "--ro-bind", "/usr", "/usr",
        "--symlink", "usr/lib64", "/lib64",
        "--symlink", "usr/lib", "/lib",
        "--symlink", "usr/bin", "/bin",
        "--ro-bind", "/etc/fonts", "/etc/fonts",
        "--ro-bind-try", "/etc/ld.so.cache", "/etc/ld.so.cache",
        "--ro-bind-try", "/etc/alternatives", "/etc/alternatives",
        "--ro-bind-try", "/etc/libreoffice", "/etc/libreoffice",  # Debian keeps LO config here
        "--ro-bind-try", "/var/cache/fontconfig", "/var/cache/fontconfig",
        "--proc", "/proc",
        "--dev", "/dev",
        "--size", str(256 * MiB), "--tmpfs", "/tmp",
        *(argument for path in read for argument in ("--ro-bind", path, path)),
        "--bind", str(workdir), WORK,
        "--chdir", WORK,
        "--",
        *command,
    ]  # fmt: skip


def _landlock(command, workdir: Path, read: tuple[str, ...]) -> list[str]:
    # No mount namespace here: the work directory keeps its real path.
    # Only the sandbox path itself, not a "work" directory inside another path.
    command = [re.sub(rf"(?<![\w.-]){WORK}(?=/|$)", lambda _: str(workdir), part) for part in command]
    environment = ["PATH=/usr/bin", f"HOME={workdir}", f"TMPDIR={workdir}", "LANG=C.UTF-8"]
    return [
        sys.executable,
        "-I",
        "-S",
        JAIL,
        str(workdir),
        *read,
        "--",
        "/usr/bin/env",
        "-i",
        *environment,
        *command,
    ]


def run(
    argv: list[str],
    workdir: Path,
    *,
    timeout: float,
    cpu: int = 60,
    memory: int = 1024 * MiB,
    file_size: int = 200 * MiB,
    read: tuple[str, ...] = (),
) -> str:
    """Run argv in the sandbox and return the (truncated) standard output.

    `read` names further directories of program code the tool may read and execute.
    """
    workdir = Path(workdir).resolve()
    command = _limits(argv, cpu, memory, file_size)
    if settings.SANDBOX == "bwrap" and os.access(BWRAP, os.X_OK):
        command = _bwrap(command, workdir, read)
    elif settings.SANDBOX == "landlock":
        command = _landlock(command, workdir, read)
    else:
        raise SandboxUnavailable(f"sandbox {settings.SANDBOX!r} is not available")
    if not os.access(PRLIMIT, os.X_OK):
        raise SandboxUnavailable("prlimit is missing")
    # A file instead of a pipe: the file size limit then also bounds the output.
    with tempfile.TemporaryFile() as stdout:
        try:
            process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=stdout,
                stderr=subprocess.DEVNULL,
                env={},
                cwd=workdir,
                start_new_session=True,
            )
        except OSError as error:
            raise SandboxUnavailable(str(error)) from error
        try:
            returncode = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired as error:
            raise SandboxTimeout(argv[0]) from error
        finally:
            _kill_group(process)
        if returncode != 0:
            raise SandboxError(f"{argv[0]} exited with {returncode}")
        stdout.seek(0)
        return stdout.read(MAX_STDOUT_BYTES).decode("utf-8", "replace")


def _kill_group(process: subprocess.Popen) -> None:
    """Stop the tool and whatever it left behind."""
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait()


def check(workdir: Path) -> None:
    """Fail early if this host cannot build the sandbox (e.g. user namespaces disabled)."""
    try:
        run(["/usr/bin/true"], workdir, timeout=30)
    except SandboxError as error:
        raise SandboxUnavailable(str(error)) from error
