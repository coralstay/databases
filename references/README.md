---
title: databases-references
description: databases 트랙의 18종 원서 코퍼스, 연결 오픈소스 패키지 8종, 스크립트·테스트 적용 표준 목록
authors: [coralstay, ai-antigravity]
license: AGPL-3.0-only
status: draft
created_date: '2026-12-19'
updated_date: '2026-12-20'
---

# databases 참고 자료 및 출처

<!-- [왜] 트랙이 다루는 18종 원서 코퍼스(contents/), 연결 오픈소스 매니페스트(.opensource/), 공통 스크립트·테스트가 준수하는 국제·보안 표준의 출처를 명시한다. -->
<!-- [동작] .opensource/BOOK_OSS_MAP.json, .tool-versions, contents/ 목록과 scripts/*.sh·tests/*.py 머리말에 인용된 표준 규격을 정리한다. -->
<!-- [확인] .opensource/BOOK_OSS_MAP.json(total_books=18, linked_packages_count=6) 및 contents/ 하위 18개 디렉터리 대조로 확인한다. -->
<!-- [한계] 원서 PDF 본문은 저작권 보호를 위해 .gitignore로 격리하며 저장소에 직접 포함하지 않는다. -->

## 1. 대상 도서 코퍼스 (`contents/`, 18종)

`.opensource/BOOK_OSS_MAP.json` 및 `contents/` 기준 18개 도서 코퍼스 슬러그는 다음과 같다.

| 계열 | 도서 코퍼스 슬러그 |
| :--- | :--- |
| **MySQL / MongoDB** | `mysql8.0-1`, `mysql8.0-2`, `real-mongoDB` |
| **Oracle 성능 고도화 · 튜닝** | `친절한-SQL-튜닝`, `오라클-성능-고도화-해법-인덱스와-조인`, `오라클-성능-고도화-원리와-해법-옵티마이저와-쿼리변환`, `오라클-성능-고도화-원리와-해법-소트튜닝과-파티션-병렬처리`, `오라클-성능-고도화-원리와-해법-아키텍처-및-트랜잭션-동시성제어`, `오라클-성능-고도화-데이터베이스-3대-튜닝요소` |
| **SQL 실전 · 자격** | `SQL-개발자-기출문제-핵심-500제`, `SQL-안티패턴`, `SQL-전문가-가이드`, `sql-cookbook`, `sqlp1`, `sqlp2`, `데이터-분석을-위한-SQL-레시피`, `러닝-SQL`, `실용-SQL` |

## 2. 연결 오픈소스 패키지 (`.opensource/` · `.tool-versions`)

- **도서 바인딩 패키지 6종** (`.opensource/BOOK_OSS_MAP.json` · `MANIFEST.json`): `postgres` (`REL_17_2`), `mysql-server` (`mysql-8.0.40`), `sqlite` (`version-3.48.0`), `sqlite-doc` (`3.48.0`), `mongo` (`r8.0.4`), `sqlfluff` (`3.3.0`)
- **컨테이너 · 런타임 도구** (`.tool-versions` · `.opensource/`): `python` (`3.14.11`), `podman` (`v6.1.4`), `docker-compose` (`v5.6.1`)
- **테이블 리팩토링 · 스키마 마이그레이션 참조 도구** (`freeride/references/registry.yaml` 등록): `squawk` (PostgreSQL 마이그레이션 락·DDL 린터), `pgroll` (PostgreSQL 무중단 가역 스키마 마이그레이션), `gh-ost` (MySQL 무트리거 온라인 스키마 변경), `flyway` (버전 관리 SQL 마이그레이션)

## 3. 데이터베이스 테이블 리팩토링 표준 및 원전 ([`docs/database-table-refactoring.md`](../docs/database-table-refactoring.md))

| 영역 | 원전 · 공식 규격 | 출처 URL |
| :--- | :--- | :--- |
| **진화적 데이터베이스 리팩토링** | Scott W. Ambler & Pramod J. Sadalage, *Refactoring Databases* (`ISBN 9780321293534`) | <https://martinfowler.com/articles/evodb.html> |
| **무중단 전환 패턴** | Martin Fowler & Danilo Sato, *Parallel Change (Expand and Contract)* | <https://martinfowler.com/bliki/ParallelChange.html> |
| **PostgreSQL 락-안전 DDL** | PostgreSQL Official Documentation — Explicit Locking & Online DDL | <https://www.postgresql.org/docs/current/explicit-locking.html> |
| **MySQL 8.0 온라인 DDL** | MySQL 8.0 Reference Manual — InnoDB and Online DDL Operations | <https://dev.mysql.com/doc/refman/8.0/en/innodb-online-ddl.html> |

## 4. 적용 표준 및 보안 계약 (`scripts/` · `tests/`)

| 영역 | 적용 표준 · 규격 | 근거 위치 |
| :--- | :--- | :--- |
| **명령줄 규약** | `POSIX.1-2024 §12.2`, `clig.dev`, `NO_COLOR` | `scripts/help.sh`, `locate.sh`, `snippets.sh` |
| **SQL 어휘 검증** | `ISO/IEC 9075 (SQL Lexical Syntax)` | `scripts/test.sh` |
| **경로 · 권한 보안** | `MITRE CWE-22/59/62/88/367/426/636/732/755`, `OWASP ASVS v5.0`, `NIST SP 800-218 SSDF` | `scripts/run.sh`, `test.sh`, `reset.sh` |
| **테스트 · 품질** | `ISO/IEC 25010:2023`, `ISO/IEC/IEEE 29119-4`, `PEP 8`, `PEP 257` | `tests/test_*.py` |
| **상위 계열 저장소** | [`coralstay/freeride`](https://github.com/coralstay/freeride), [`coralstay/doctree`](https://github.com/coralstay/doctree), [`coralstay/coralstay`](https://github.com/coralstay/coralstay) | [`README.md`](../README.md) |
