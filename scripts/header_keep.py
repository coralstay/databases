# -*- coding: utf-8 -*-
# ---
# title: header_keep
# description: 생성 스크립트가 파일을 다시 쓸 때 기존 파일 맨 위의 source-header 헤더를 새 내용 앞에 그대로 보존하는 keep_header 도우미
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-11-12'
# updated_date: '2026-11-12'
# task: TASK-37
# ---
"""생성기가 파일을 통째로 다시 써도 source-header 헤더가 사라지지 않게 하는 도우미.

keep_header(path, new_text) 는 path 의 기존 파일 맨 위에 헤더가 있으면 같은 위치에 그
헤더를 그대로 new_text 에 넣어 돌려주고, 없으면 new_text 를 그대로 돌려준다.
새 헤더를 만들지 않고 날짜도 고치지 않는다. 표준 라이브러리만 쓴다.
"""

import re
from pathlib import Path
from typing import List, Optional, Tuple

# source-header.py 의 COMMENT_PREFIX 와 같은 확장자 → 접두사 표. md 는 접두사 없음.
PREFIX = {
    **dict.fromkeys((".py", ".sh", ".bash", ".yaml", ".yml", ".toml", ".rb"), "#"),
    **dict.fromkeys(
        (".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".c", ".h", ".cpp", ".hpp",
         ".kt", ".swift"),
        "//",
    ),
    **dict.fromkeys((".sql", ".lua"), "--"),
    ".md": "",
}

ENCODING_RE = re.compile(r"^[ \t\f]*#.*?coding[:=][ \t]*[-\w.]+")
# 진짜 source-header 헤더인지 가르는 필드. 지킬(Jekyll) 프론트 매터에는 없다.
MARKER_KEYS = ("authors:", "license:")  # ---- 1


def _split_lines(text: str) -> List[str]:
    """줄바꿈(\\n, \\r\\n 포함)을 그대로 붙인 채로 줄을 나눈다."""
    return re.findall(r"[^\n]*\n|[^\n]+", text)


def _unprefix(line: str, prefix: str) -> Optional[str]:
    """`<prefix> text` 에서 text 를 꺼낸다. 접두사가 아니면 None."""
    s = line.rstrip("\r\n")
    if not prefix:
        return s
    if s == prefix:
        return ""
    if s.startswith(prefix + " "):
        return s[len(prefix) + 1:]
    return None


def _start(lines: List[str], prefix: str) -> int:
    """헤더가 시작할 수 있는 줄 위치. shebang 과 coding 줄은 건너뛴다."""
    i = 0
    if prefix and i < len(lines) and lines[i].startswith("#!"):
        i += 1
    while prefix == "#" and i < len(lines) and i < 2 and ENCODING_RE.match(lines[i]):
        i += 1
    return i


def _find_header(lines: List[str], prefix: str) -> Optional[Tuple[int, int]]:
    """맨 위 헤더의 [시작, 끝) 줄 범위. 없거나 닫히지 않았거나 지킬 프론트 매터면 None."""
    i = _start(lines, prefix)
    if i >= len(lines) or (_unprefix(lines[i], prefix) or "").strip() != "---":
        return None
    keys = set()
    for j in range(i + 1, len(lines)):
        body = _unprefix(lines[j], prefix)
        if body is None:
            return None
        if body.strip() == "---":
            if all(k in keys for k in MARKER_KEYS):
                return i, j + 1
            return None
        for k in MARKER_KEYS:
            if body.startswith(k):
                keys.add(k)
    return None


def keep_header(path, new_text: str) -> str:
    """path 의 기존 헤더를 new_text 같은 위치에 그대로 넣어 돌려준다(멱등)."""
    p = Path(path)
    prefix = PREFIX.get(p.suffix.lower())
    if prefix is None or not p.is_file():
        return new_text
    old_lines = _split_lines(p.read_bytes().decode("utf-8"))
    found = _find_header(old_lines, prefix)
    if found is None:
        return new_text
    header = "".join(old_lines[found[0]:found[1]])
    if not header.endswith("\n"):
        header += "\n"
    new_lines = _split_lines(new_text)
    if _find_header(new_lines, prefix) is not None:
        return new_text
    at = _start(new_lines, prefix)
    return "".join(new_lines[:at]) + header + "".join(new_lines[at:])


# ======== 노트 ========
# 1 진짜 헤더 판별
#   설명: snippets.py 의 블로그 포스트는 지킬 프론트 매터(`---` 블록)로 시작한다. 같은 `---` 블록이라도 authors 와 license 가 둘 다 있어야 source-header 헤더로 본다. 그래야 포스트 본문의 프론트 매터를 헤더로 착각해 중복하지 않는다.
#   관련: dev-tools/source-header/source-header.py (필수 필드 REQUIRED)
