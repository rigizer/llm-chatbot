import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from backend.index import KnowledgeBase


class IndexTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name) / "corpus"
        self.db = Path(tmp.name) / "db"
        self.data.mkdir()

    def test_lookup(self):
        folder = self.data / "topics"
        folder.mkdir()
        (folder / "plans.md").write_text(
            "# 데이트 계획\n\n한강에서 산책하자.\n\n출처: https://example.org/walk",
            encoding="utf-8",
        )
        (folder / "late.txt").write_text("늦은 답장에 대한 사과", encoding="utf-8")
        index = KnowledgeBase(self.data, self.db)
        self.assertEqual(index.count(), 2)
        self.assertEqual(index.search("한강에서 산책할까?", 1), [{
            "title": "데이트 계획", "source": "https://example.org/walk",
            "excerpt": "한강에서 산책하자.",
        }])
        self.assertEqual(index.search("늦은 답장", 5)[0]["source"], "topics/late.txt")
        self.assertEqual(index.search("우주선 발사", 3), [])
        self.assertEqual(index.search(" ", 3), [])

    def test_short_topic_in_long_document(self):
        (self.data / "support.md").write_text(
            "# 기분 전환과 위로\n" + " ".join(f"문장{i}" for i in range(95)),
            encoding="utf-8",
        )
        index = KnowledgeBase(self.data, self.db)
        self.assertEqual(index.search("오늘 위로해줘", 1)[0]["title"], "기분 전환과 위로")
        self.assertEqual(index.search("오늘 우리", 3), [])

    def test_restart_edit_delete(self):
        path = self.data / "notes.txt"
        path.write_text("첫 만남 준비 " * 150, encoding="utf-8")
        first = KnowledgeBase(self.data, self.db)
        self.assertGreater(first.count(), 1)
        self.assertEqual(KnowledgeBase(self.data, self.db).count(), first.count())
        path.write_text("이별 후 마음 정리", encoding="utf-8")
        updated = KnowledgeBase(self.data, self.db)
        self.assertEqual(updated.count(), 1)
        self.assertEqual(updated.search("만남", 1), [])
        path.unlink()
        empty = KnowledgeBase(self.data, self.db)
        self.assertEqual(empty.count(), 0)
        self.assertEqual(empty.search("이별", 1), [])

    def test_bundled_seed(self):
        import json
        from unittest.mock import patch
        from backend.index import SEED, build_seed

        data = SEED.parents[1] / "data"
        seed = json.loads(SEED.read_text(encoding="utf-8"))
        self.assertEqual(seed, build_seed(data))
        with patch("backend.index._embed", side_effect=AssertionError("recomputed")):
            index = KnowledgeBase(data, self.db)
        self.assertEqual(index.count(), len(seed))
        self.assertIn("노란 우산", index.search("우리 처음 만난 날 기억나?", 1)[0]["excerpt"])
