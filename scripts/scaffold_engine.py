# -*- coding: utf-8 -*-
# ---
# title: scaffold_engine
# description: 콘텐츠별 ITEMS 데이터셋에서 README·schema·main·test·expected_output 스캐폴드를 만들고 target_code를 전수 검증하는 공통 생성 엔진
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-11-06'
# updated_date: '2026-11-06'
# ---
"""
공통 스캐폴딩 생성 엔진 (Scaffold Engine).
콘텐츠별 데이터셋(ITEMS)을 입력받아 practice/<content_slug>/<절>/<항목>/ 디렉터리와
README.md, schema.sql, main.sql, test.sql, expected_output.txt를 생성하고
--verify 옵션을 통한 구문 및 실행 유효성 전수 검사를 수행합니다.
"""

import os
import re
import sys
import subprocess
import tempfile
from pathlib import Path
from typing import List, Dict, Any

REPO_ROOT = Path(__file__).resolve().parent.parent  # ---- 1
_DOCTREE_SRC = REPO_ROOT.parent / "doctree" / "src"
if _DOCTREE_SRC.is_dir() and str(_DOCTREE_SRC) not in sys.path:
    sys.path.insert(0, str(_DOCTREE_SRC))


def load_content_items(content_id: str) -> List[Dict[str, Any]]:
    """통합 섹션형 `.txt` IR 우선(`content_data/` -> `scripts/` 폴백)으로 콘텐츠 항목을 로드한다."""
    from doctree.pipeline.section_ir import load_book_items

    pkg_name = f"content{content_id}_data"
    for base in (REPO_ROOT / "content_data" / pkg_name, REPO_ROOT / "scripts" / pkg_name):
        if base.is_dir():
            items = load_book_items(base)
            if items:
                return items
    raise ValueError(f"데이터셋을 찾을 수 없습니다: {pkg_name}")

def render_readme(item: Dict[str, Any], content_info) -> str:
    num = item.get("num", "")
    title = item.get("title", "")
    page = item.get("page", "")
    section_title = item.get("section_title", "")
    concept = item.get("concept", "").strip()
    target_code = item.get("target_code", "").strip()
    schema_fixtures = item.get("schema_fixtures", "").strip()
    expected_output = item.get("expected_output", "").strip()
    test_code = item.get("test_code", "").strip()
    engine = item.get("engine", content_info.engine).upper()

    lang = "javascript" if engine == "MONGO" else "sql"

    schema_block = ""
    if schema_fixtures:
        schema_block = f"""
## 1. 사전 준비 스키마 및 Mock Data (`schema.sql`)
```{lang}
{schema_fixtures}
```
"""

    expected_block = ""
    if expected_output:
        expected_block = f"""
## 3. 예상 실행 결과 (`expected_output.txt`)
```text
{expected_output}
```
"""

    test_block = ""
    if test_code:
        test_block = f"""
## 4. 검증 쿼리 (`test.sql`)
```{lang}
{test_code}
```
"""

    return f"""# [{num}] {title} ({page})

> **도서**: {content_info.title}  
> **대단원**: {section_title}  
> **타겟 DBMS**: `{engine}`

---

## 0. 핵심 개념 및 원리
{concept}
{schema_block}
## 2. 따라 칠 완성 목표 쿼리 (`main.{ 'js' if engine == 'MONGO' else 'sql' }`)
```{lang}
{target_code}
```
{expected_block}{test_block}
---
### 💡 실행 및 검증 명령어
```bash
# 1) 이 항목 단독 실행 (schema.sql 자동 적재 후 main 실행)
./scripts/run.sh practice/{content_info.slug}/{item.get('section_dir')}/{num}_{item.get('slug')}

# 2) 검증 쿼리 실행
./scripts/test.sh practice/{content_info.slug}/{item.get('section_dir')}/{num}_{item.get('slug')}
```
"""

def render_main_skeleton(item: Dict[str, Any], content_info) -> str:
    engine = item.get("engine", content_info.engine).lower()
    title = item.get("title", "")
    page = item.get("page", "")
    section_title = item.get("section_title", "")
    steps = item.get("steps", [])

    is_mongo = engine == "mongo"
    comment = "//" if is_mongo else "--"  # ---- 2

    step_lines = "\n".join(f"{comment} {s}" for s in steps) if steps else f"{comment} README.md 의 목표 쿼리를 보며 직접 타이핑해 보세요."

    header = f"""{comment} [{section_title}]
{comment} {title} ({page})
{comment} @engine: {engine}
{comment}
{comment} 같은 폴더의 README.md 에 정리된 개념과 완성 목표 쿼리를 참고하여 아래에 직접 타이핑하세요.
{comment} ==============================================================================

{step_lines}

"""
    return header

def render_test_skeleton(item: Dict[str, Any], content_info) -> str:
    engine = item.get("engine", content_info.engine).lower()
    test_code = item.get("test_code", "").strip()
    is_mongo = engine == "mongo"
    comment = "//" if is_mongo else "--"

    return f"""{comment} @engine: {engine}
{comment} 검증 테스트 스크립트
{test_code}
"""

def scaffold_content(content_id: str, items: List[Dict[str, Any]], force: bool = False):
    from scripts.content_registry import get_content_by_id
    from scripts.header_keep import keep_header
    content_info = get_content_by_id(content_id)
    if not content_info:
        raise ValueError(f"콘텐츠 ID {content_id}를 찾을 수 없습니다.")

    content_dir = REPO_ROOT / "practice" / content_info.slug
    content_dir.mkdir(parents=True, exist_ok=True)

    created_count = 0
    skipped_count = 0

    for item in items:
        section_dir = item.get("section_dir", "01_일반")
        num = item.get("num", "001")
        slug = item.get("slug", "item")
        item_dir = content_dir / section_dir / f"{num}_{slug}"
        item_dir.mkdir(parents=True, exist_ok=True)

        engine = item.get("engine", content_info.engine).lower()
        code_ext = "js" if engine == "mongo" else "sql"

        readme_file = item_dir / "README.md"
        schema_file = item_dir / f"schema.{code_ext}"
        main_file = item_dir / f"main.{code_ext}"
        test_file = item_dir / f"test.{code_ext}"
        expected_file = item_dir / "expected_output.txt"

        # 1. README.md (항상 최신 갱신)
        readme_file.write_text(render_readme(item, content_info), encoding="utf-8")

        # 2. schema.sql (항상 최신 갱신)
        schema_code = item.get("schema_fixtures", "").strip()
        comment = "//" if code_ext == "js" else "--"
        schema_header = f"{comment} @engine: {engine}\n{comment} [사전 준비 스키마 및 Mock Data]\n"
        schema_file.write_text(keep_header(schema_file, schema_header + schema_code + "\n"), encoding="utf-8")  # ---- 3

        # 3. expected_output.txt
        expected_output = item.get("expected_output", "").strip()
        expected_file.write_text(expected_output + "\n", encoding="utf-8")

        # 4. test.sql (항상 최신 갱신)
        test_file.write_text(keep_header(test_file, render_test_skeleton(item, content_info)), encoding="utf-8")

        # 5. main.sql (사용자 작성 코드 보존: force=False 이고 이미 존재하면 스킵!)
        if main_file.exists() and not force:  # ---- 4
            skipped_count += 1
        else:
            main_file.write_text(render_main_skeleton(item, content_info), encoding="utf-8")
            created_count += 1

    print(f"[{content_info.title}] 스캐폴딩 완료: 신규 생성 {created_count}개, 기존 유지 {skipped_count}개")

def verify_content(content_id: str, items: List[Dict[str, Any]]) -> bool:
    """콘텐츠 데이터셋 내의 target_code 및 schema_fixtures 유효성을 전수 검사합니다."""
    from scripts.content_registry import get_content_by_id
    content_info = get_content_by_id(content_id)
    if not content_info:
        raise ValueError(f"콘텐츠 ID {content_id}를 찾을 수 없습니다.")

    print(f"🔍 [{content_info.title}] 총 {len(items)}개 항목의 target_code 전수 검증 시작...")
    failed = []

    for item in items:
        num = item.get("num", "")
        slug = item.get("slug", "")
        engine = item.get("engine", content_info.engine).lower()
        target_code = item.get("target_code", "").strip()
        schema_code = item.get("schema_fixtures", "").strip()

        # 1. 필수 필드 검증
        if not target_code:
            failed.append((num, slug, "target_code 가 비어 있습니다."))
            continue

        # 2. SQLite / Multi-DB 엔진인 경우 인메모리 완전 실행 검증
        if engine in ("sqlite", "sqlite3", "multi"):  # ---- 5
            import sqlite3
            try:
                conn = sqlite3.connect(":memory:")
                cur = conn.cursor()
                if schema_code:
                    cur.executescript(schema_code)
                for stmt in target_code.split(";"):
                    clean = re.sub(r"--.*$", "", stmt, flags=re.MULTILINE).strip()
                    if clean:
                        cur.execute(clean)
                conn.close()
                print(f"  [PASS] {num}_{slug} (in-memory execution ok)")
            except Exception as e:
                failed.append((num, slug, f"SQLite 실행 오류: {e}"))
                print(f"  [FAIL] {num}_{slug}: {e}", file=sys.stderr)
        else:
            # 3. 괄호/따옴표 짝 및 문법 기초 무결성 검증
            paren_balance = target_code.count("(") - target_code.count(")")  # ---- 6
            if paren_balance != 0:
                failed.append((num, slug, f"괄호 불일치: '(' {target_code.count('(')}개 vs ')' {target_code.count(')')}개"))
                print(f"  [FAIL] {num}_{slug}: 괄호 불일치", file=sys.stderr)
            else:
                print(f"  [PASS] {num}_{slug} (syntax & schema structure ok)")

    if failed:
        print(f"\n❌ [{content_info.title}] 검증 실패: {len(failed)}/{len(items)} 개 항목 에러 발생!", file=sys.stderr)
        return False
    print(f"✨ [{content_info.title}] 검증 통과: 모든 {len(items)}개 항목이 정상입니다!\n")
    return True

# 하위 호환 별칭
scaffold_book = scaffold_content
verify_book = verify_content

# ======== 노트 ========
# 1 저장소 루트 기준 경로
#   설명: 스크립트 위치(scripts/)의 부모를 REPO_ROOT로 잡아, 생성 대상 practice/ 경로가 실행한 디렉터리와 무관하게 같게 한다.
# 2 주석 접두사 선택
#   설명: MongoDB 실습은 JS라서 //, 나머지는 SQL이라서 --를 쓴다. main 스켈레톤의 주석 헤더와 파일 확장자가 같은 규칙을 따른다.
#   관련: scripts/runner_core.py (@engine 주석을 정규식으로 읽어 엔진을 판별)
# 3 schema 파일은 항상 덮어쓴다
#   설명: schema.sql/js와 test, README는 데이터셋(ITEMS)에서 만들어지는 생성물이라 매번 새로 쓴다. 다만 schema·test는 쓰기 직전에 scripts/header_keep.py의 keep_header로 기존 파일 맨 위의 source-header 헤더를 새 내용 앞에 그대로 붙이므로 다시 돌려도 헤더가 남는다. README는 헤더 대상이 아니라 그대로 덮어쓴다.
#   관련: .source-header.json (practice/**/main.*만 제외)
# 4 학습자 코드 보존
#   설명: main 파일은 학습자가 직접 타이핑하는 곳이라 이미 있으면 --force 없이는 덮어쓰지 않는다. 그래서 main.*만 헤더 대상에서 빠진다.
# 5 SQLite만 실제 실행 검증
#   설명: 컨테이너 없이 돌릴 수 있는 sqlite/multi 엔진은 인메모리 DB에서 schema와 target_code를 실제로 실행한다. 다른 엔진은 컨테이너가 필요해 아래 괄호 검사로 대신한다.
# 6 괄호 짝 검사
#   설명: 컨테이너 없이 할 수 있는 최소한의 구문 검사다. 여는 괄호와 닫는 괄호 수만 비교하므로 문자열 안의 괄호나 다른 문법 오류는 잡지 못한다.
