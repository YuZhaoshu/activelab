"""Host-side Linux restrictions for the two trusted M2 adapters.

Run before third-party imports. No root, driver calls, links to a robot or network
probes. These controls are for the internal rehearsal, not an untrusted code service.
"""
import ctypes as ct
import errno
import os
from pathlib import Path
import socket
import sys


def device_node(uuid):
    """NVML indices and character device minors need not match."""
    import stat
    matches = []
    for path in Path('/proc/driver/nvidia/gpus').glob('*/information'):
        info = dict((k.strip(), v.strip()) for k,v in
                    (row.split(':',1) for row in path.read_text().splitlines() if ':' in row))
        if info.get('GPU UUID')==uuid:
            minor = int(info['Device Minor'])
            dev = Path(f'/dev/nvidia{minor}')
            status = dev.stat()
            if not stat.S_ISCHR(status.st_mode) or os.minor(status.st_rdev) != minor:
                raise RuntimeError('mismatched GPU device node')
            matches.append(dev)
    if len(matches)!=1:
        raise RuntimeError('expected exactly one GPU matching CUDA_VISIBLE_DEVICES')
    return matches[0]


def restrict(runtime, checkpoint, code, scratch, gpu):
    if sys.platform != 'linux' or os.uname().machine != 'x86_64':
        raise RuntimeError('M2 requires Linux x86_64')
    for descriptor in range(3):
        if os.readlink('/proc/self/fd/' + str(descriptor)).startswith('socket:'):
            raise RuntimeError('expected stdio with no network descriptors')
    libc = ct.CDLL(None, use_errno=True)
    sc = ct.CDLL('libseccomp.so.2', use_errno=True)
    def checked(result):
        if result < 0:
            raise OSError(ct.get_errno(), 'cannot install offline restrictions')
        return result
    checked(libc.prctl(38, 1, 0, 0, 0))  # PR_SET_NO_NEW_PRIVS
    # Restrict filesystem access before OpenPI, JAX and the policy are imported.
    abi = checked(libc.syscall(444, 0, 0, 1))
    if abi < 3:
        raise RuntimeError('Landlock ABI 3+ required')
    access = ct.c_uint64((1 << 15) - 1)
    rule = checked(libc.syscall(444, ct.byref(access), ct.sizeof(access), 0))
    class PathRule(ct.Structure):
        _pack_ = 1
        _fields_ = [('rights', ct.c_uint64), ('parent_fd', ct.c_int32)]
    def allow(path, rights):
        fd = os.open(path, os.O_PATH | os.O_CLOEXEC)
        try:
            attr = PathRule(rights, fd)
            checked(libc.syscall(445, rule, 1, ct.byref(attr), 0))
        finally:
            os.close(fd)
    rx = 1 | 4 | 8
    for directory in ('/usr', '/bin', '/lib', '/lib64', '/etc', '/sys', '/proc',
                      runtime, checkpoint, code):
        allow(directory, rx)
    devices = ['null','zero','urandom','random']
    gpu_info = {}
    if gpu != 'cpu':
        uuid = os.environ['CUDA_VISIBLE_DEVICES']
        node = device_node(uuid)
        devices.extend(['nvidiactl','nvidia-uvm','nvidia-uvm-tools',node.name])
        gpu_info = dict(index=int(gpu),uuid=uuid,device_node=str(node))
        # CUDA names its own threads via /proc/self/task/<tid>/comm.
        allow('/proc/self/task', 2 | (1 << 14))
    for device in devices:
        file = Path('/dev') / device
        if file.exists():
            allow(file, 2 | 4)
    if gpu != 'cpu' and Path('/dev/nvidia-caps').is_dir():
        allow('/dev/nvidia-caps', 2 | 4 | 8)
    allow(scratch, access.value)
    checked(libc.syscall(446, rule, 0))
    os.close(rule)

    # Only local Unix sockets are permitted. Block io_uring creation as well.
    sc.seccomp_init.restype = ct.c_void_p
    sc.seccomp_syscall_resolve_name.argtypes = [ct.c_char_p]
    sc.seccomp_rule_add_array.argtypes = [ct.c_void_p, ct.c_uint32, ct.c_int, ct.c_uint, ct.c_void_p]
    sc.seccomp_load.argtypes = sc.seccomp_release.argtypes = [ct.c_void_p]
    sc.seccomp_release.restype = None
    ctx = sc.seccomp_init(0x7fff0000)
    if not ctx:
        raise RuntimeError('seccomp_init')
    class Comparison(ct.Structure):
        _fields_ = [('arg',ct.c_uint), ('op',ct.c_int), ('a',ct.c_uint64), ('b',ct.c_uint64)]
    deny = 0x00050000 | errno.EPERM
    for name in (b'socket', b'socketpair', b'io_uring_setup'):
        nr = sc.seccomp_syscall_resolve_name(name)
        if nr < 0:
            raise RuntimeError('unrecognized syscall')
        cond = Comparison(0, 1, socket.AF_UNIX, 0)  # SCMP_CMP_NE
        match = name != b'io_uring_setup'
        checked(sc.seccomp_rule_add_array(ctx, deny, nr, int(match), ct.byref(cond) if match else None))
    checked(sc.seccomp_load(ctx))
    sc.seccomp_release(ctx)
    checks = {}
    for family in (socket.AF_INET, socket.AF_INET6):
        try:
            with socket.socket(family, socket.SOCK_STREAM):
                raise RuntimeError('internet sockets available')
        except PermissionError as exc:
            if exc.errno != errno.EPERM:
                raise
            checks[family.name] = 'EPERM'
    return dict(landlock_abi=abi, internet_socket_tests=checks, no_new_privileges=True, gpu=gpu_info,
                network='seccomp: AF_UNIX only', filesystem='Landlock, job scratch writable')
