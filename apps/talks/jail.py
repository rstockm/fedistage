"""Confine this process with Landlock and seccomp, then exec the given command.

For hosts that forbid user namespaces (so bubblewrap cannot run), such as Cloudron.
Usage: python -I -S jail.py WORKDIR [CODEDIR...] -- COMMAND [ARG...]
Any failure to confine exits non-zero before the command starts.
"""

import ctypes
import errno
import os
import socket
import sys

# Landlock, ABI 1 (Linux 5.13). The syscall numbers are the same on all architectures.
CREATE_RULESET, ADD_RULE, RESTRICT_SELF = 444, 445, 446
EXECUTE, WRITE_FILE, READ_FILE, READ_DIR = 1, 2, 4, 8
REMOVE_DIR, REMOVE_FILE = 16, 32
MAKE_DIR, MAKE_REG, MAKE_SOCK, MAKE_FIFO, MAKE_SYM = 128, 256, 512, 1024, 4096
ALL = (1 << 13) - 1
READ = READ_FILE | READ_DIR
WORKSPACE = (
    READ | WRITE_FILE | REMOVE_DIR | REMOVE_FILE | MAKE_DIR | MAKE_REG | MAKE_SOCK | MAKE_FIFO | MAKE_SYM
)
RULES = [
    ("/usr", READ | EXECUTE),
    ("/etc/fonts", READ),
    ("/etc/libreoffice", READ),
    ("/etc/alternatives", READ),
    ("/var/cache/fontconfig", READ),
    ("/etc/ld.so.cache", READ_FILE),
    ("/dev/null", READ_FILE | WRITE_FILE),
    ("/dev/urandom", READ_FILE),
    # LibreOffice puts its local IPC socket here. No reading or listing: other files stay private.
    ("/tmp", MAKE_SOCK | REMOVE_FILE),
]

# Denied with EPERM. Landlock ABI 1 covers neither the network nor signals nor file metadata.
DENIED = (
    # io_uring would bypass the socket rule below
    "io_uring_setup", "io_uring_enter", "io_uring_register",
    # other processes of the same user
    "kill", "tkill", "rt_sigqueueinfo", "rt_tgsigqueueinfo", "pidfd_open", "pidfd_send_signal",
    "pidfd_getfd", "ptrace", "process_vm_readv", "process_vm_writev",
    # stay in the process group, so that a timeout can stop everything
    "setsid", "setpgid",
    # files outside the workspace
    "truncate", "chown", "fchown", "lchown", "fchownat", "chmod", "fchmod", "fchmodat",
    "setxattr", "lsetxattr", "fsetxattr", "removexattr", "lremovexattr", "fremovexattr",
    # kernel surface
    "unshare", "setns", "mount", "umount2", "pivot_root", "chroot", "bpf", "perf_event_open",
    "userfaultfd", "keyctl", "add_key", "request_key",
)  # fmt: skip
ALLOW, ERRNO = 0x7FFF0000, 0x00050000
NOT_EQUAL, MASKED_EQUAL = 1, 7


class _PathBeneath(ctypes.Structure):
    _pack_ = 1
    _layout_ = "ms"
    _fields_ = [("allowed_access", ctypes.c_uint64), ("parent_fd", ctypes.c_int32)]


class _Compare(ctypes.Structure):
    _fields_ = [
        ("arg", ctypes.c_uint),
        ("op", ctypes.c_int),
        ("datum_a", ctypes.c_uint64),
        ("datum_b", ctypes.c_uint64),
    ]


def _checked(result: int) -> int:
    if result < 0:
        raise OSError(ctypes.get_errno(), "confinement failed")
    return result


def restrict_files(workdir: str, code: list[str]) -> None:
    libc = ctypes.CDLL(None, use_errno=True)
    libc.syscall.restype = ctypes.c_long
    handled = ctypes.c_uint64(ALL)
    ruleset = _checked(
        libc.syscall(CREATE_RULESET, ctypes.byref(handled), ctypes.c_size_t(8), ctypes.c_uint(0))
    )
    for path, access in [*RULES, *((path, READ | EXECUTE) for path in code), (workdir, WORKSPACE)]:
        try:
            descriptor = os.open(path, os.O_PATH)
        except FileNotFoundError:
            continue
        rule = _PathBeneath(access, descriptor)
        _checked(libc.syscall(ADD_RULE, ruleset, ctypes.c_int(1), ctypes.byref(rule), ctypes.c_uint(0)))
        os.close(descriptor)
    _checked(libc.prctl(38, 1, 0, 0, 0))  # PR_SET_NO_NEW_PRIVS
    _checked(libc.syscall(RESTRICT_SELF, ruleset, ctypes.c_uint(0)))
    os.close(ruleset)


def restrict_syscalls() -> None:
    lib = ctypes.CDLL("libseccomp.so.2", use_errno=True)
    lib.seccomp_init.restype = ctypes.c_void_p
    context = ctypes.c_void_p(lib.seccomp_init(ALLOW))
    if not context.value:
        raise OSError("seccomp_init failed")

    def rule(name: str, error: int, *compare: _Compare) -> None:
        number = lib.seccomp_syscall_resolve_name(name.encode())
        if number == -1:
            raise OSError(f"unknown syscall {name}")
        array = (_Compare * len(compare))(*compare)
        result = lib.seccomp_rule_add_array(context, ERRNO | error, number, len(compare), array)
        if result < 0:
            raise OSError(-result, f"seccomp rule for {name}")

    for name in DENIED:
        rule(name, errno.EPERM)
    # No network: only local Unix sockets, which LibreOffice needs.
    rule("socket", errno.EPERM, _Compare(0, NOT_EQUAL, socket.AF_UNIX, 0))
    # Landlock ABI 1 lets open(O_RDONLY | O_TRUNC) empty any file of this user.
    truncating = os.O_TRUNC | os.O_ACCMODE
    rule("open", errno.EPERM, _Compare(1, MASKED_EQUAL, truncating, os.O_TRUNC))
    rule("openat", errno.EPERM, _Compare(2, MASKED_EQUAL, truncating, os.O_TRUNC))
    rule("openat2", errno.ENOSYS)  # its flags are not filterable; callers fall back to openat
    rule("prlimit64", errno.EPERM, _Compare(0, NOT_EQUAL, 0, 0))  # only the own limits
    if lib.seccomp_load(context) != 0:
        raise OSError("seccomp_load failed")


def main(argv: list[str]) -> None:
    split = argv.index("--") if "--" in argv else 0
    command = argv[split + 1 :]
    if split < 1 or not command:
        raise SystemExit("usage: jail.py WORKDIR [CODEDIR...] -- COMMAND [ARG...]")
    workdir, *code = argv[:split]
    restrict_files(workdir, code)
    restrict_syscalls()
    os.execv(command[0], command)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except OSError as error:
        print(f"jail: {error}", file=sys.stderr)
        raise SystemExit(126) from None
