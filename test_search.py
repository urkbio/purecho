"""搜索行为回归测试（stdlib unittest，无需额外依赖）。

运行：
    python -m unittest test_search -v

覆盖：
1. 非 ASCII 大小写差异（正文 Äpfel / 查询 äpfel）不会被漏召回——
   这是移除 SQL ILIKE 预筛选后必须保证的行为。
2. 独立页面（is_page=True）不出现在搜索结果中。
3. _search_pagination 与「全量加载 + search_posts」的原始行为
   结果顺序完全一致（不丢结果、不改排序）。
4. load_only 使 content 列不被加载（保留这次优化的内存收益）。
"""
import os
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta

# 在 import app 之前固定运行环境，确保无论用户本地 .env 如何配置，
# 测试都走开发配置，不会因缺 SECRET_KEY 而抛 RuntimeError。
os.environ["APP_ENV"] = "development"
os.environ.setdefault("SECRET_KEY", "test-secret-key")

# 用隔离的临时 DATA_DIR，绝不触碰真实数据库。
_TMP_DIR = tempfile.mkdtemp(prefix="purecho_test_search_")
os.environ["DATA_DIR"] = _TMP_DIR

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app  # noqa: E402
from models import Post, db  # noqa: E402
from services.data_manager import _plain_text  # noqa: E402
from services.search import search_posts  # noqa: E402


_BASE = datetime(2026, 1, 1, 12, 0, 0)


def _seed():
    rows = [
        # slug, title, content, is_page, day_offset
        ("aepfel", "水果", "今天吃了一个 \u00c4pfel", False, 10),
        ("md-guide", "Markdown 指南", "markdown 渲染说明", False, 9),
        ("about-page", "关于", "这是独立页面，也含 \u00c4pfel 一词", True, 8),
        ("essay", "随笔", "无关内容", False, 7),
    ]
    for slug, title, content, is_page, day in rows:
        ts = _BASE + timedelta(days=day)
        db.session.add(Post(
            slug=slug,
            title=title,
            content=content,
            plain_text=_plain_text(content),
            is_page=is_page,
            created_at=ts,
            updated_at=ts,
        ))
    db.session.commit()


class SearchRegressionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with app.app.app_context():
            db.create_all()
            _seed()

    @classmethod
    def tearDownClass(cls):
        with app.app.app_context():
            db.session.remove()
            db.engine.dispose()
        shutil.rmtree(_TMP_DIR, ignore_errors=True)

    @staticmethod
    def _slugs(results):
        return [r["post"].slug for r in results]

    def test_non_ascii_case_not_dropped(self):
        """正文 Äpfel，查询 äpfel（非 ASCII 大小写差异）必须命中。"""
        with app.app.app_context():
            results = app._search_pagination(
                "\u00e4pfel", 1, 100, Post.created_at.desc()).items
        self.assertIn("aepfel", self._slugs(results))

    def test_page_excluded(self):
        """独立页面（is_page=True）不应出现，即便含关键词。"""
        with app.app.app_context():
            results = app._search_pagination(
                "\u00c4pfel", 1, 100, Post.created_at.desc()).items
        slugs = self._slugs(results)
        self.assertNotIn("about-page", slugs)
        self.assertIn("aepfel", slugs)

    def test_equivalent_to_full_scan(self):
        """结果与「全量加载 + search_posts」的顺序完全一致。"""
        queries = [
            "\u00e4pfel", "\u00c4PFEL", "markdown", "MARKDOWN",
            "关于", "\u00c4pfel", "xyz", "的",
        ]
        order_bys = [Post.created_at.desc(), Post.updated_at.desc()]
        with app.app.app_context():
            for q in queries:
                for order_by in order_bys:
                    full = search_posts(
                        Post.query.filter_by(is_page=False)
                        .order_by(order_by).all(), q,
                    )
                    opt = app._search_pagination(
                        q, 1, 100, order_by).items
                    self.assertEqual(
                        self._slugs(full), self._slugs(opt),
                        msg=f"query={q!r} order_by={order_by}",
                    )

    def test_content_column_not_loaded(self):
        """load_only 应使 content 列延迟加载，不随查询载入内存。"""
        with app.app.app_context():
            results = app._search_pagination(
                "\u00e4pfel", 1, 100, Post.created_at.desc()).items
            self.assertTrue(results)
            self.assertNotIn("content", results[0]["post"].__dict__)


if __name__ == "__main__":
    unittest.main()
