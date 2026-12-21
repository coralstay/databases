# ---
# title: tests/__init__.py
# description: freeride/databases 트랙 스크립트 검증 테스트 패키지 초기화 모듈
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-12-12'
# updated_date: '2026-12-12'
# ---
# [왜] Python 표준 라이브러리 unittest.defaultTestLoader.discover(".")가 저장소 루트에서
#   tests/ 하위 테스트 모듈을 자동 탐색하려면 tests 패키지를 식별할 __init__.py가 필요하다.
#   참고 도서: 『Code Complete 2』 Ch.7·8, 『Building Evolutionary Architectures 2nd Ed.』.
#   참고 표준: Python unittest Test Discovery (https://docs.python.org/3/library/unittest.html#test-discovery),
#   PEP 257 (https://peps.python.org/pep-0257/).
# [동작] 입력: 패키지 임포트 또는 unittest 탐색기 호출 → 처리: 패키지 네임스페이스 초기화 →
#   출력: 저장소 루트에서 `python3 -B -m unittest`가 tests/test_*.py 전체를 자동 발견
# [확인] python3 -B -m unittest, pytest, arch-fitness.py --strict tests,
#   ruff check --no-cache --select D100,D101,D103,D104,SIM105 tests,
#   source-header lint --strict scripts tests 통과
# [한계] 테스트 탐색기용 패키지 마커이며 런타임 부작용이나 동적 초기화를 수행하지 않는다.

"""Test suite package for freeride/databases track scripts."""

# ruff: noqa: ERA001

from __future__ import annotations
