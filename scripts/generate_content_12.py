#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ---
# title: generate_content_12
# description: 러닝 SQL 실습 트랙(practice/12_learning_sql)의 스캐폴드를 만들고 검증하는 생성기
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-11-06'
# updated_date: '2026-11-06'
# ---
"""
Generator for Content 12: 러닝 SQL (Learning SQL)
-> practice/12_learning_sql/
"""

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from scripts.scaffold_engine import load_content_items, scaffold_content, verify_content
ITEMS = load_content_items("12")

def main():
    parser = argparse.ArgumentParser(description="Generate practice scaffolds for Content 12")
    parser.add_argument("--force", action="store_true", help="기존 main.sql 파일도 강제로 덮어쓰기")
    parser.add_argument("--verify", action="store_true", help="target_code 유효성 전수 검증")
    args = parser.parse_args()

    if args.verify:
        verify_content("12", ITEMS)
    else:
        scaffold_content("12", ITEMS, force=args.force)

if __name__ == "__main__":
    main()
