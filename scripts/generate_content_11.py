#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ---
# title: generate_content_11
# description: 데이터 분석을 위한 SQL 레시피 실습 트랙(practice/11_sql_recipes_data_analysis)의 스캐폴드를 만들고 검증하는 생성기
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-11-06'
# updated_date: '2026-11-06'
# ---
"""
Generator for Content 11: 데이터 분석을 위한 SQL 레시피
-> practice/11_sql_recipes_data_analysis/
"""

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from scripts.scaffold_engine import load_content_items, scaffold_content, verify_content
ITEMS = load_content_items("11")

def main():
    parser = argparse.ArgumentParser(description="Generate practice scaffolds for Content 11")
    parser.add_argument("--force", action="store_true", help="기존 main.sql 파일도 강제로 덮어쓰기")
    parser.add_argument("--verify", action="store_true", help="target_code 유효성 전수 검증")
    args = parser.parse_args()

    if args.verify:
        verify_content("11", ITEMS)
    else:
        scaffold_content("11", ITEMS, force=args.force)

if __name__ == "__main__":
    main()
