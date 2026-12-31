"""Offline submission transport (POSIX, Python 3.10+, standard library).

Only read the uncompressed GNU tar subset written by pack_tree. An archive is
a package/ tree and selfcheck.json, in deterministic order for reproducibility.
One pass per operation, including SHA-256. No extraction helpers, subprocesses,
permissions from other users, executable hooks or shared temp directories.
Use a trusted private parent for dest, an immutable input and an independently
approved digest. Integrity does not imply the model is safe to run. The caller
still needs to verify the report and package semantics before admission.
"""
import hashlib
import os
from pathlib import Path
import re
import stat
import tarfile
import tempfile

MAX_PAYLOAD = 64 << 30
MAX_ARCHIVE = 65 << 30
MAX_REPORT = 16 << 20
MAX_ENTRIES = 250_000
MAX_NAME = 2048
MAX_DEPTH = 64
_BLOCK = tarfile.BLOCKSIZE
_CHUNK = 4 << 20
_ZERO = bytes(_BLOCK)


def _require(ok, message):
    if not ok:
        raise ValueError(message)


class _Limits:
    def __init__(self):
        self.count = self.total = 0
        self.report = self.files = False

    def add(self, name, directory, size):
        self.count += 1
        self.total += size
        _require(self.count <= MAX_ENTRIES and 0 <= size and self.total <= MAX_PAYLOAD,
                 '提交文件数量或总大小超限。')
        _require(not directory or size == 0, '目录不能带数据。')
        parts = name.split('/')
        _require(len(parts) <= MAX_DEPTH and len(name.encode()) <= MAX_NAME and
                 all(p not in ('', '.', '..') and len(p.encode()) <= 255 for p in parts)
                 and not re.search(r'[\\:\x00-\x1f\x7f]', name), '不安全或过长的归档路径。')
        if name == 'selfcheck.json':
            _require(not directory and 0 < size <= MAX_REPORT, '自测报告大小或类型无效。')
            self.report = True
        elif name == 'package':
            _require(directory, 'package 应为目录。')
        else:
            _require(parts[0] == 'package', '仅允许 package/ 和 selfcheck.json。')
            self.files |= not directory

    def finish(self):
        _require(self.files and self.report, '缺少 package 内容或 selfcheck.json。')


def _header(name, directory, size, executable):
    item = tarfile.TarInfo(name)
    item.type = tarfile.DIRTYPE if directory else tarfile.REGTYPE
    item.mode = 0o700 if directory or executable else 0o600
    item.size = size
    return item.tobuf(tarfile.GNU_FORMAT, 'utf-8', 'strict')


def _copy(read, write, size):
    while size:
        data = read(min(_CHUNK, size))
        _require(data, '源文件或归档意外截断。')
        write(data)
        size -= len(data)


def _open_file(path):
    # O_NONBLOCK also prevents a swapped FIFO from blocking the caller.
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, '仅允许普通文件，禁止链接。')
    except BaseException:
        os.close(fd)
        raise
    return os.fdopen(fd, 'rb')


def _stamp(src):
    info = os.fstat(src.fileno())
    return info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _new_path(path):
    path = Path(path).absolute()
    _require(path.name not in ('', '.', '..'), '需要指定新的文件或目录。')
    if os.path.lexists(path):
        raise FileExistsError(str(path))
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def pack_tree(root: Path, output: Path) -> str:
    """Atomically write a new .tar and return the hex SHA-256 of its exact bytes."""
    root = Path(root)
    _require(stat.S_ISDIR(root.lstat().st_mode), '提交根目录不能是链接。')
    root = root.resolve(strict=True)
    _require(root not in Path(output).resolve().parents, '归档应保存在提交目录之外。')
    _require({p.name for p in root.iterdir()} == {'package', 'selfcheck.json'},
             '提交目录应仅包含 package/ 和 selfcheck.json。')
    return pack_submission(root / 'package', root / 'selfcheck.json', output)


def pack_submission(package: Path, report: Path, output: Path) -> str:
    """Pack separate package and report paths without staging any source files."""
    package, report = Path(package), Path(report)
    _require(stat.S_ISDIR(package.lstat().st_mode), 'package 不能是链接。')
    _require(stat.S_ISREG(report.lstat().st_mode), '自测报告应为普通文件。')
    package = package.resolve(strict=True)
    _require(package not in Path(output).resolve().parents and package not in report.resolve().parents,
             '归档和报告应保存在 package 目录之外。')
    output = _new_path(output)
    limits, digest = _Limits(), hashlib.sha256()
    with tempfile.TemporaryDirectory(dir=output.parent, prefix='.pack-') as tmp:
        pending = Path(tmp) / 'upload.tar'
        with pending.open('xb') as stream:
            def emit(data):
                _require(stream.tell() + len(data) <= MAX_ARCHIVE, '归档大小超限。')
                stream.write(data)
                digest.update(data)

            def visit(path, name):
                info = path.lstat()
                if stat.S_ISDIR(info.st_mode):
                    limits.add(name, True, 0)
                    emit(_header(name, True, 0, False))
                    for child in sorted(path.iterdir()):
                        visit(child, name + '/' + child.name)
                    return
                _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
                         f'禁止链接与特殊文件 {name!r}。')
                with _open_file(path) as src:
                    before = _stamp(src)
                    size = before[0]
                    limits.add(name, False, size)
                    emit(_header(name, False, size, info.st_mode & 0o111))
                    _copy(src.read, emit, size)
                    _require(before == _stamp(src), '打包期间源文件变动。')
                    emit(bytes(-size % _BLOCK))

            visit(package, 'package')
            visit(report, 'selfcheck.json')
            limits.finish()
            emit(_ZERO * 2)
            emit(bytes(-stream.tell() % tarfile.RECORDSIZE))
            stream.flush()
            os.fchmod(stream.fileno(), 0o600)
            os.fsync(stream.fileno())
        os.link(pending, output)  # atomic publication, refuses existing output
    return digest.hexdigest()


def _parse(block):
    try:
        return tarfile.TarInfo.frombuf(block, 'utf-8', 'surrogateescape')
    except tarfile.TarError as exc:
        raise ValueError('无效的 tar 文件头。') from exc


def _member(block, read):
    # Only a single bounded GNU longname record can precede an entry. Do not
    # ask the general tar parser to allocate PAX/sparse/extension data.
    item = _parse(block)
    if item.type == tarfile.GNUTYPE_LONGNAME:
        _require(100 < item.size <= MAX_NAME + 2, '长文件名记录大小无效。')
        raw = read(item.size + (-item.size % _BLOCK))
        following = read(_BLOCK)
        block += raw + following
        item = _parse(following)
        name = raw.partition(b'\0')[0].decode('utf-8')
        if item.isdir():
            name = name.removesuffix('/')
    else:
        name = item.name
    _require(item.type in (tarfile.REGTYPE, tarfile.DIRTYPE) and 0 <= item.size <= MAX_PAYLOAD,
             '归档中含链接、特殊条目或无效大小。')
    _require(block == _header(name, item.isdir(), item.size, item.mode & 0o111),
             '归档元数据不符合 SDK 规范，请使用 pack 命令。')
    return name, item


def unpack_tree(archive: Path, dest: Path, expected_sha256: str) -> None:
    """Validate and extract to a *new* directory, publishing only on full success."""
    _require(isinstance(expected_sha256, str) and re.fullmatch('[0-9a-fA-F]{64}', expected_sha256),
             '需要完整 SHA-256。')
    limits, digest = _Limits(), hashlib.sha256()
    dest = _new_path(dest)
    with _open_file(archive) as src, tempfile.TemporaryDirectory(dir=dest.parent, prefix='.unpack-') as tmp:
        before = _stamp(src)
        _require(0 < before[0] <= MAX_ARCHIVE, '归档大小无效。')
        stage = Path(tmp) / 'stage'
        stage.mkdir(mode=0o700)

        def read(size):
            data = src.read(size)
            _require(len(data) == size, '提交归档意外截断。')
            digest.update(data)
            return data

        while (block := read(_BLOCK)) != _ZERO:
            name, item = _member(block, read)
            limits.add(name, item.isdir(), item.size)
            target = stage / name
            # Each directory must be declared exactly once before its children.
            # Only regular files and directories can ever exist in this stage.
            if item.isdir():
                target.mkdir(mode=0o700)
            else:
                with target.open('xb') as out:
                    _copy(read, out.write, item.size)
                    os.fchmod(out.fileno(), item.mode)
                _require(not any(read(-item.size % _BLOCK)), '文件填充区有额外数据。')
        limits.finish()
        _require(read(_BLOCK) == _ZERO and not any(read(-src.tell() % tarfile.RECORDSIZE))
                 and not src.read(1) and before == _stamp(src), '归档尾部无效或文件有改动。')
        _require(digest.hexdigest() == expected_sha256.lower(), '归档 SHA-256 不匹配。')
        if os.path.lexists(dest):
            raise FileExistsError(str(dest))
        stage.rename(dest)
