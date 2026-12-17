import os
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from core.analysis import analyze
from core.scanner import info, TYPES
from core.organizer import Log
from core.duplicate import CHUNK
import core.duplicate as dup


def tick(*args):
    pass


class Cases(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "다운로드"
        self.root.mkdir()
        self.log = Log(Path(tmp.name))

    def put(self, name, data=b"data"):
        p = self.root / name
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_bytes(data)
        return info(p)

    def scan(self, **opts):
        return analyze(self.root, opts)

    def test_categories(self):
        for n, (kind, exts) in enumerate(TYPES.items()):
            f = self.put("예제." + (exts.split() or ["zzz"])[0].upper())
            self.assertEqual(f.kind, kind)
        jobs = self.scan()[3]
        self.assertEqual(self.log.run("분류", jobs, tick), (10, []))
        self.assertEqual(self.scan(recursive=True)[3], [])
        self.assertEqual(self.log.run("복구", self.log.rows(True), tick), (10, []))
        self.assertEqual(len(self.scan()[0]), 10)

    def test_collision(self):
        old = self.put("문서/a.txt", b"old")
        self.put("a.txt")
        jobs = self.scan()[3]
        self.assertEqual(jobs[0][1].name, "a (1).txt")
        self.log.run("분류", jobs, tick)
        self.put("a.txt", b"new")
        self.assertEqual(self.log.run("복구", self.log.rows(True), tick)[0], 0)
        self.assertEqual(old.path.read_bytes(), b"old")

    def test_similar(self):
        self.put("보고서 (1).docx")
        self.put("보고서.docx")
        self.put("보고서_최종2.docx", b"edit")
        _, groups, families, _, _ = self.scan()
        self.assertEqual(groups[0][0].path.name, "보고서.docx")
        self.assertEqual(len(groups[0]), 2)
        self.assertEqual(len(families[0]), 2)

    def test_large(self):
        self.put("a", b"a"*CHUNK)
        self.put("b", b"a"*CHUNK)
        self.put("c", b"a"*(CHUNK//2)+b"X"+b"a"*(CHUNK//2-1))
        self.put("d", b"b"*CHUNK)
        self.put("unique", b"only")
        with patch.object(dup, "digest", wraps=dup.digest) as h:
            self.assertEqual(len(self.scan()[1][0]), 2)
            self.assertEqual(h.call_count, 7)

    def test_collision_hash(self):
        self.put("a", b"1")
        self.put("b", b"2")
        with patch.object(dup, "digest", return_value=b"1"):
            self.assertFalse(self.scan()[1])

    def test_exclusion(self):
        self.put("test/a")
        self.put("real/b")
        self.assertEqual(len(self.scan()[0]), 0)
        self.assertEqual(len(self.scan(recursive=True, exclude="TEST")[0]), 1)

    def test_changed(self):
        a,b=self.put("a"),self.put("b")
        b.path.write_bytes(b"new")
        self.assertEqual(self.log.run("휴지통", [(a,b)], tick)[0], 0)
        self.assertTrue(a.path.exists())

    def test_priority(self):
        self.put("보고서.docx")
        b=self.put("원본/보고서 (1).docx")
        self.assertEqual(self.scan(recursive=True,priority="원본")[1][0][0],b)

    def test_keep(self):
        a,b=self.put("a"),self.put("b")
        self.assertEqual(self.log.run("휴지통", [(a,b),(b,a)], tick)[0], 0)
        self.assertTrue(a.path.exists() and b.path.exists())

    def test_trash_failure(self):
        def fail(path):
            raise OSError("blocked")
        a,b=self.put("a"),self.put("b")
        self.assertEqual(self.log.run("휴지통", [(a,b)], tick, fail)[0], 0)
        self.assertTrue(a.path.exists())

    def test_recycle(self):
        a,b=self.put("FileFit_test.txt"),self.put("FileFit_test (1).txt")
        self.assertEqual(self.log.run("휴지통", [(b,a)], tick), (1, []))
        self.assertTrue(a.path.exists() and not b.path.exists())

    def test_empty(self):
        self.assertEqual(self.scan(), ([],[],[],[],[]))
        self.put("a", b"")
        self.put("b", b"")
        self.assertEqual(len(self.scan()[1]), 1)

    def test_cancel(self):
        self.put("a")
        def cancel(*args):
            raise InterruptedError()
        with self.assertRaises(InterruptedError):
            analyze(self.root, {}, cancel)

