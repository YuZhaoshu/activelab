"""Run with python3 -B -m unittest participant.test_archive_io."""
import hashlib
import os
from pathlib import Path
import stat
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from participant import archive_io as ar


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.src = self.base / 'submit'
        self.pkg = self.src / 'package'
        self.pkg.mkdir(parents=True)
        self.policy = self.pkg / 'policy.py'
        self.policy.write_text('raise SystemExit("must never run")')
        self.report = self.src / 'selfcheck.json'
        self.report.write_text('{"verdict":"SMOKE_OK"}')
        self.bundle = self.base / 'transfer.tar'
        self.dest = self.base / 'unpacked'

    def reject_pack(self):
        with self.assertRaises((ValueError, OSError)):
            ar.pack_tree(self.src, self.bundle)
        self.assertFalse(self.bundle.exists())
        self.assertFalse(list(self.base.glob('.pack-*')))

    def reject_unpack(self, data, expected=None):
        self.bundle.write_bytes(data)
        with self.assertRaises((ValueError, OSError)):
            ar.unpack_tree(self.bundle, self.dest, expected or hashlib.sha256(data).hexdigest())
        self.assertFalse(self.dest.exists())
        self.assertFalse(list(self.base.glob('.unpack-*')))

    def test_roundtrip(self):
        prefix = self.pkg / 'runtime' / 'env' / 'bin'
        prefix.mkdir(parents=True)
        binary = prefix / 'python'
        binary.write_bytes(bytes(range(256)) * 18000)
        binary.chmod(0o755)
        (prefix / 'empty').mkdir()
        (prefix / 'LICENSE NOTICE').touch()
        nested = prefix / ('模型' * 30)
        nested.mkdir()
        (nested / '权重.bin').write_bytes(b'weights')
        digest = ar.pack_tree(self.src, self.bundle)
        self.assertEqual(digest, hashlib.sha256(self.bundle.read_bytes()).hexdigest())
        with tarfile.open(self.bundle, 'r:') as reader:
            self.assertEqual({name.rstrip('/') for name in reader.getnames()},
                             {str(p.relative_to(self.src)) for p in self.src.rglob('*')})
        ar.unpack_tree(self.bundle, self.dest, digest)
        self.assertEqual(ar.pack_tree(self.dest, self.base / 'same.tar'), digest)
        for p in self.src.rglob('*'):
            q = self.dest / p.relative_to(self.src)
            self.assertEqual(stat.S_IMODE(q.stat().st_mode),
                             0o700 if p.is_dir() or p == binary else 0o600)
            if p.is_file():
                self.assertEqual(p.read_bytes(), q.read_bytes())

    def test_separate_package_and_report(self):
        digest = ar.pack_tree(self.src, self.bundle)
        model = self.pkg.rename(self.base / 'custom-model')
        report = self.report.rename(self.base / 'report.json')
        second = self.base / 'other.tar'
        self.assertEqual(ar.pack_submission(model, report, second), digest)
        self.assertEqual(self.bundle.read_bytes(), second.read_bytes())
        with self.assertRaises(ValueError):
            ar.pack_submission(model, report, model / 'nested' / 'loop.tar')
        with self.assertRaises(ValueError):
            ar.pack_submission(model, model / 'policy.py', self.base / 'bad.tar')

    def test_overwrite_and_recursive_pack(self):
        with self.assertRaises(ValueError):
            ar.pack_tree(self.src, self.pkg / 'recursive.tar')
        digest = ar.pack_tree(self.src, self.bundle)
        with self.assertRaises(FileExistsError):
            ar.pack_tree(self.src, self.bundle)
        self.dest.mkdir()
        with self.assertRaises(FileExistsError):
            ar.unpack_tree(self.bundle, self.dest, digest)
        self.assertFalse(list(self.dest.iterdir()))

    def test_no_links_or_special_files(self):
        bad = self.pkg / 'bad'
        for make in (lambda: bad.symlink_to(self.policy), lambda: bad.symlink_to(self.src),
                     lambda: os.link(self.policy, bad), lambda: os.mkfifo(bad)):
            make()
            self.reject_pack()
            bad.unlink()

    def test_wrong_root_layout(self):
        (self.src / 'private').mkdir()
        self.reject_pack()
        (self.src / 'private').rmdir()
        self.report.write_bytes(b'')
        self.reject_pack()
        self.report.unlink()
        self.reject_pack()

    def test_invalid_integrity_and_truncation(self):
        digest = ar.pack_tree(self.src, self.bundle)
        data = self.bundle.read_bytes()
        for cut in (0, 1, 512, 1040, -1):
            self.reject_unpack(data[:cut])
        self.reject_unpack(data, 'a' * 64)
        self.reject_unpack(data.replace(b'must never run', b'must never RUN'), digest)
        self.reject_unpack(data, 'no digest')
        self.reject_unpack(data + data)
        self.reject_unpack(b'\xff' + data[1:])
        self.reject_unpack(data[:-1] + b'Z')

    def test_duplicate_or_missing_parent(self):
        ar.pack_tree(self.src, self.bundle)
        data = self.bundle.read_bytes()
        # package/ then policy.py (one header and one padded block)
        self.reject_unpack(data[:1536] + data[512:1536] + data[1536:-1024])
        self.reject_unpack(data[512:] + bytes(512))

    def test_unsafe_paths(self):
        for name in ('../escape', '/escape', 'package/../../escape', 'package/./escape',
                     'package//escape', 'package/..\\escape', 'package/bad\nline',
                     'package/' + 'a/' * ar.MAX_DEPTH + 'deep'):
            with self.subTest(name=name):
                data = (ar._header('package', True, 0, False)
                        + ar._header(name, False, 0, False)
                        + ar._header('selfcheck.json', False, 2, False) + b'{}')
                self.reject_unpack(data.ljust(tarfile.RECORDSIZE, b'\0'))
                self.assertFalse((self.base / 'escape').exists())

    def test_untrusted_header_types(self):
        for typ in (tarfile.LNKTYPE, tarfile.SYMTYPE, tarfile.FIFOTYPE, tarfile.CHRTYPE,
                    tarfile.BLKTYPE, tarfile.XHDTYPE, tarfile.GNUTYPE_SPARSE, tarfile.GNUTYPE_LONGNAME):
            info = tarfile.TarInfo('package/fake')
            info.type = typ
            info.mode = 0o600
            info.size = 1 << 34
            info.linkname = '../escape'
            self.reject_unpack(info.tobuf(tarfile.GNU_FORMAT))

    def test_limits(self):
        ar.pack_tree(self.src, self.bundle)
        data = self.bundle.read_bytes()
        self.bundle.unlink()
        for key in ('MAX_ENTRIES', 'MAX_ARCHIVE', 'MAX_PAYLOAD', 'MAX_REPORT', 'MAX_NAME'):
            with self.subTest(key=key), patch.object(ar, key, 1):
                self.reject_pack()
                self.reject_unpack(data)
                self.bundle.unlink()

    def test_large_header_without_allocating_28_gib(self):
        header = ar._header('package/model.bin', False, 28 << 30, False)
        self.assertEqual(ar._parse(header).size, 28 << 30)
        self.reject_unpack(ar._header('package', True, 0, False) + header)


if __name__ == '__main__':
    unittest.main()
