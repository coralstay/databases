#!/usr/bin/env bash
# ---
# title: test
# description: 실습 폴더 하나의 test.sql/test.js 단언 검증을 runner_core.py의 --test 모드로 실행하는 래퍼
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-11-06'
# updated_date: '2026-11-06'
# ---
# ==============================================================================
# Database / SQL Test Runner
# 사용법:
#   ./scripts/test.sh practice/01_real_mysql_1/08_인덱스/08_03_01_b_tree_range_scan
# ==============================================================================
set -euo pipefail
cd "$(dirname "$0")/.."

if [ "$#" -lt 1 ]; then
  echo "사용법: $0 <폴더경로>" >&2
  exit 1
fi

if [ -x "/opt/homebrew/bin/python3" ]; then
  PY="/opt/homebrew/bin/python3"
elif [ -x "/usr/bin/python3" ]; then
  PY="/usr/bin/python3"
else
  PY="python3"
fi

"$PY" scripts/runner_core.py "$1" --test
