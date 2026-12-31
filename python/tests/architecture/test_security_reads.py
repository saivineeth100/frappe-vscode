"""Unit tests for guarded bounded source-byte acquisition in security.py."""

from __future__ import annotations

import os
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

PYTHON_DIR = pathlib.Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

from frappe_engine.models import digest_source_bytes
from frappe_engine.security import (
    AuthorizedBytes,
    FileTooLargeError,
    SensitivePathError,
    SourceDecodeError,
    SourceIdentityChangedError,
    decode_strict_utf8,
    detect_newline_kind,
    read_authorized_bytes,
    safe_read_text,
)


class TestGuardedByteAcquisition(unittest.TestCase):
    """Verify read_authorized_bytes, strict UTF-8 decoding, and boundary guards."""

    def test_authorized_read_returns_exact_bytes_stat_and_digest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "bench"
            target = root / "apps" / "my_app" / "my_app" / "api.py"
            target.parent.mkdir(parents=True, exist_ok=True)
            payload = "a\U0001f600b\r\n\u00e7".encode("utf-8")
            target.write_bytes(payload)

            acquired = read_authorized_bytes(target, (root,))
            self.assertIsInstance(acquired, AuthorizedBytes)
            self.assertEqual(acquired.raw_bytes, payload)
            self.assertEqual(acquired.size_bytes, len(payload))
            self.assertEqual(acquired.byte_digest, digest_source_bytes(payload))
            self.assertIsNotNone(acquired.file_identity)
            self.assertEqual(acquired.file_identity, (acquired.dev, acquired.ino))

            decoded = decode_strict_utf8(acquired.raw_bytes)
            self.assertEqual(decoded, "a\U0001f600b\r\n\u00e7")
            self.assertEqual(detect_newline_kind(decoded), "crlf")

    def test_exact_2mb_boundary_inclusive_and_plus_one_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            exact_file = root / "exact.py"
            over_file = root / "over.py"
            exact_bytes = b"a" * 2_000_000
            exact_file.write_bytes(exact_bytes)
            over_file.write_bytes(exact_bytes + b"b")

            acquired = read_authorized_bytes(exact_file, (root,))
            self.assertEqual(acquired.size_bytes, 2_000_000)
            self.assertEqual(len(acquired.raw_bytes), 2_000_000)

            with self.assertRaises(FileTooLargeError):
                read_authorized_bytes(over_file, (root,))

            with self.assertRaises(ValueError):
                read_authorized_bytes(exact_file, (root,), max_bytes=-1)
            with self.assertRaises(ValueError):
                read_authorized_bytes(exact_file, (root,), max_bytes=True)  # type: ignore[arg-type]

    def test_empty_roots_traversal_symlink_escape_and_secret_denylist_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            bench = base / "bench"
            outside = base / "outside.py"
            outside.write_text("secret = 1\n", encoding="utf-8")

            ok_file = bench / "apps" / "my_app" / "api.py"
            ok_file.parent.mkdir(parents=True, exist_ok=True)
            ok_file.write_text("x = 1\n", encoding="utf-8")

            # Empty roots MUST be rejected for diagnostic byte acquisition.
            with self.assertRaises(SensitivePathError):
                read_authorized_bytes(ok_file, ())

            # Outside root & traversal.
            with self.assertRaises(SensitivePathError):
                read_authorized_bytes(outside, (bench,))
            with self.assertRaises(SensitivePathError):
                read_authorized_bytes(bench / "apps" / ".." / ".." / "outside.py", (bench,))

            # Denylisted secret files inside root.
            secret_paths = [
                bench / ".env",
                bench / "sites" / "site1" / "site_config.json",
                bench / "apps" / "my_app" / "private.key",
                bench / "apps" / "my_app" / "cert.pem",
                bench / "sites" / "site1" / "private" / "files" / "dump.txt",
            ]
            for sp in secret_paths:
                sp.parent.mkdir(parents=True, exist_ok=True)
                sp.write_text("SECRET=1\n", encoding="utf-8")
                with self.assertRaises(SensitivePathError):
                    read_authorized_bytes(sp, (bench,))

            # Symlink escaping authorized root.
            escape_link = bench / "apps" / "my_app" / "escape.py"
            os.symlink(outside, escape_link)
            with self.assertRaises(SensitivePathError):
                read_authorized_bytes(escape_link, (bench,))

    def test_non_regular_file_and_identity_drift_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            subdir = root / "subdir"
            subdir.mkdir()
            with self.assertRaises(OSError):
                read_authorized_bytes(subdir, (root,))

            target = root / "race.py"
            target.write_bytes(b"hello\n")

            real_fstat = os.fstat
            calls = {"count": 0}

            def _drifting_fstat(fd: int) -> os.stat_result:
                calls["count"] += 1
                st = real_fstat(fd)
                if calls["count"] == 2:
                    # Simulate a concurrent modification between pre-read and post-read fstat.
                    values = list(st)
                    values[8] = values[8] + 10  # st_mtime
                    return os.stat_result(values)
                return st

            with mock.patch("os.fstat", side_effect=_drifting_fstat):
                with self.assertRaises(SourceIdentityChangedError):
                    read_authorized_bytes(target, (root,))

    def test_strict_utf8_rejects_malformed_bytes_while_legacy_safe_read_text_tolerates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            bad = root / "bad_utf8.py"
            bad.write_bytes(b"ok\xff\xfeend")

            acquired = read_authorized_bytes(bad, (root,))
            with self.assertRaises(SourceDecodeError):
                decode_strict_utf8(acquired.raw_bytes)

            # Legacy safe_read_text preserves tolerant replacement behavior.
            tolerant = safe_read_text(bad, (root,))
            self.assertIn("\ufffd", tolerant)

    def test_detect_newline_kind(self) -> None:
        self.assertEqual(detect_newline_kind(""), "none")
        self.assertEqual(detect_newline_kind("single line"), "none")
        self.assertEqual(detect_newline_kind("a\nb\n"), "lf")
        self.assertEqual(detect_newline_kind("a\r\nb\r\n"), "crlf")
        self.assertEqual(detect_newline_kind("a\rb\r"), "cr")
        self.assertEqual(detect_newline_kind("a\nb\r\nc"), "mixed")
        self.assertEqual(detect_newline_kind("a\rb\nc"), "mixed")


from frappe_engine.security import read_bounded_regular_bytes


class TestRegularBytesSymlinkRejection(unittest.TestCase):
    def test_security_read_bounded_regular_bytes_rejects_direct_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            real_file = pathlib.Path(tmp) / "real.json"
            real_file.write_text('{"ok": true}', encoding="utf-8")
            link_file = pathlib.Path(tmp) / "link.json"
            os.symlink(real_file, link_file)

            self.assertEqual(read_bounded_regular_bytes(real_file), b'{"ok": true}')
            with self.assertRaises(OSError):
                read_bounded_regular_bytes(link_file)

if __name__ == "__main__":
    unittest.main()
