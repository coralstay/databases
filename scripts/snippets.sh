#!/usr/bin/env bash
# ---
# title: snippets
# description: doctree가 있으면 그것으로, 없으면 grep으로 @snippet 태그를 검색하는 스니펫 검색 래퍼
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-11-06'
# updated_date: '2026-11-06'
# ---
# 프로젝트 내 핵심 코드 스니펫([[snippet]] / @snippet) 검색·검증·추출기
set -euo pipefail
if command -v doctree >/dev/null 2>&1; then
  exec doctree snippet "$@"
fi
query="${1:-@snippet}"
grep -rn "$query" practice tips 2>/dev/null || true
