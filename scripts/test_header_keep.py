# ---
# title: test_header_keep
# description: scripts/header_keep.py 의 keep_header 가 접두사별로 헤더를 보존하고 멱등인지 확인하는 unittest
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-11-12'
# updated_date: '2026-11-12'
# ---
"""keep_header 단위 테스트 (unittest, 자체 완결).

실행: python3 scripts/test_header_keep.py
"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from header_keep import keep_header  # noqa: E402


def block(prefix: str, extra: str = "") -> str:
    """접두사를 붙인 source-header 헤더 블록(끝 줄바꿈 포함)."""
    p = prefix + " " if prefix else ""
    body = [
        "---",
        "title: sample",
        "description: 한글 설명 그대로 보존되는지 본다   ",
        "authors: [coralstay]",
        "license: AGPL-3.0-only",
        "status: published",
        "created_date: '2026-01-02'",
        "updated_date: '2026-03-04'",
    ]
    if extra:
        body.append(extra)
    body.append("---")
    return "".join(f"{p}{line}\n" for line in body)


class KeepHeaderTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def put(self, name: str, text: str) -> Path:
        p = self.dir / name
        p.write_bytes(text.encode("utf-8"))
        return p

    # ---- 접두사별 보존 ----
    def test_md(self):
        h = block("")
        p = self.put("a.md", h + "# 옛 본문\n")
        self.assertEqual(keep_header(p, "# 새 본문\n"), h + "# 새 본문\n")

    def test_sql(self):
        h = block("--")
        p = self.put("schema.sql", h + "-- @engine: mysql\nold\n")
        self.assertEqual(keep_header(p, "-- @engine: mysql\nnew\n"), h + "-- @engine: mysql\nnew\n")

    def test_js(self):
        h = block("//")
        p = self.put("schema.js", h + "// @engine: mongo\nold\n")
        self.assertEqual(keep_header(p, "// @engine: mongo\nnew\n"), h + "// @engine: mongo\nnew\n")

    def test_swift(self):
        h = block("//")
        p = self.put("x.swift", h + "old\n")
        self.assertEqual(keep_header(p, "new\n"), h + "new\n")

    def test_py_plain(self):
        h = block("#")
        p = self.put("a.py", h + "old = 1\n")
        self.assertEqual(keep_header(p, "new = 2\n"), h + "new = 2\n")

    def test_py_shebang_and_coding(self):
        h = block("#")
        pre = "#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\n"
        p = self.put("a.py", pre + h + "old = 1\n")
        self.assertEqual(keep_header(p, pre + "new = 2\n"), pre + h + "new = 2\n")

    def test_py_coding_only(self):
        h = block("#")
        pre = "# -*- coding: utf-8 -*-\n"
        p = self.put("a.py", pre + h + "old = 1\n")
        self.assertEqual(keep_header(p, pre + "new = 2\n"), pre + h + "new = 2\n")

    def test_py_shebang_only(self):
        h = block("#")
        pre = "#!/usr/bin/env python3\n"
        p = self.put("a.py", pre + h + "old = 1\n")
        self.assertEqual(keep_header(p, pre + "new = 2\n"), pre + h + "new = 2\n")

    def test_py_new_text_without_prelude_gets_header_on_top(self):
        h = block("#")
        p = self.put("a.py", "#!/usr/bin/env python3\n" + h + "old\n")
        # 새 본문에 shebang 이 없으면 맨 위에 둔다.
        self.assertEqual(keep_header(p, "new = 2\n"), h + "new = 2\n")

    def test_sh(self):
        h = block("#")
        pre = "#!/usr/bin/env bash\n"
        p = self.put("a.sh", pre + h + "echo old\n")
        self.assertEqual(keep_header(p, pre + "echo new\n"), pre + h + "echo new\n")

    # ---- 헤더가 없거나 파일이 없을 때 ----
    def test_existing_without_header(self):
        p = self.put("a.sql", "-- @engine: mysql\nold\n")
        self.assertEqual(keep_header(p, "new\n"), "new\n")

    def test_missing_file(self):
        self.assertEqual(keep_header(self.dir / "none.sql", "new\n"), "new\n")

    def test_unknown_extension(self):
        p = self.put("a.txt", "---\ntitle: x\n---\nold\n")
        self.assertEqual(keep_header(p, "new\n"), "new\n")

    def test_header_not_at_top_is_ignored(self):
        p = self.put("a.sql", "select 1;\n" + block("--"))
        self.assertEqual(keep_header(p, "new\n"), "new\n")

    def test_unclosed_header_is_ignored(self):
        p = self.put("a.sql", "-- ---\n-- title: x\nselect 1;\n")
        self.assertEqual(keep_header(p, "new\n"), "new\n")

    def test_jekyll_front_matter_is_not_a_source_header(self):
        p = self.put("a.md", '---\ntitle: "t"\nstatus: "OK"\n---\n본문\n')
        self.assertEqual(keep_header(p, "new\n"), "new\n")

    # ---- new_text 가 이미 헤더를 가진 경우 ----
    def test_new_text_already_has_header(self):
        old = block("--")
        other = block("--", "task: TASK-9").replace("sample", "other")
        p = self.put("a.sql", old + "old\n")
        self.assertEqual(keep_header(p, other + "new\n"), other + "new\n")

    def test_new_text_has_header_for_md(self):
        old = block("")
        p = self.put("a.md", old + "old\n")
        self.assertEqual(keep_header(p, old + "new\n"), old + "new\n")

    def test_md_with_jekyll_front_matter_in_new_text(self):
        h = block("")
        jekyll = '---\ntitle: "t"\nstatus: "OK"\n---\n\n# t\n'
        p = self.put("a.md", h + jekyll)
        self.assertEqual(keep_header(p, jekyll), h + jekyll)

    # ---- 멱등 ----
    def test_idempotent(self):
        for name, prefix, pre in [
            ("a.md", "", ""),
            ("a.sql", "--", ""),
            ("a.js", "//", ""),
            ("a.py", "#", "#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\n"),
            ("a.sh", "#", "#!/usr/bin/env bash\n"),
        ]:
            with self.subTest(name=name):
                h = block(prefix)
                p = self.put(name, pre + h + "old\n")
                once = keep_header(p, pre + "new\n")
                p.write_bytes(once.encode("utf-8"))
                twice = keep_header(p, pre + "new\n")
                self.assertEqual(once, twice)
                # 이미 헤더가 든 결과를 다시 넣어도 그대로다.
                self.assertEqual(keep_header(p, once), once)
                self.assertEqual(once.count("title: sample"), 1)

    # ---- 헤더 바이트 보존 ----
    def test_header_bytes_preserved(self):
        h = block("--", "labels: [a, b]  ").replace("\n", "\r\n", 3)
        h = h.replace("title: sample", "title: 샘플 ✓")
        p = self.put("a.sql", h + "old\n")
        got = keep_header(p, "new\n")
        self.assertEqual(got.encode("utf-8"), h.encode("utf-8") + b"new\n")

    def test_old_date_not_touched(self):
        p = self.put("a.sql", block("--") + "old\n")
        self.assertIn("updated_date: '2026-03-04'", keep_header(p, "new\n"))

    def test_header_without_trailing_newline_at_eof(self):
        h = block("--")[:-1]  # 마지막 줄바꿈 없음
        p = self.put("a.sql", h)
        self.assertEqual(keep_header(p, "new\n"), h + "\nnew\n")

    def test_accepts_str_path(self):
        h = block("--")
        p = self.put("a.sql", h + "old\n")
        self.assertEqual(keep_header(str(p), "new\n"), h + "new\n")


if __name__ == "__main__":
    unittest.main()
