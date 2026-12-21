---
title: databases-docs-index
description: databases 저장소의 안내 문서, 트랙 미러링 규격, 사실 원장, 참고 출처 전체 색인
authors: [coralstay, ai-antigravity]
license: AGPL-3.0-only
status: draft
created_date: '2026-12-19'
updated_date: '2026-12-20'
---

# databases 전체 문서 색인

<!-- [왜] 저장소 루트와 docs/·references/ 아래에 흩어진 트랙 규격, 실습 가이드, 사실 원장, 참고 출처를 한 곳에서 탐색할 수 있게 묶는다. -->
<!-- [동작] docsync v2 learning_track 필수 문서 역할(mirror_spec·docs_index·references)과 트랙 보조 문서·생성 산출물 경로를 표로 색인한다. -->
<!-- [확인] ~/githubs/bin/docsync check . --strict 및 ~/githubs/bin/source-header lint --strict 실행으로 상대 링크 실존과 헤더 준수를 확인한다. -->
<!-- [한계] 원시 테스트 수집기(raw_collectors)가 연결되기 전까지 docs/docsync/facts.v1.json의 snapshots 배열은 비어 있다. -->

## 1. 문서 목록

| 문서 역할 | 경로 | 설명 |
| :--- | :--- | :--- |
| **저장소 대문** | [`README.md`](../README.md) | 5단 요약 카드, 핵심 구조, 빠른 시작, 문서 지도 |
| **트랙 · 미러링 규격** | [`docs/track-spec.md`](track-spec.md) | 1:1 디렉터리 미러링 규격, `.doctree-track.yaml` 메타데이터, 스크립트 6종 계약 |
| **참고 자료 · 출처** | [`references/README.md`](../references/README.md) | 18종 대상 도서 코퍼스, 연결 오픈소스 8종, 적용 공학 표준 목록 |
| **테이블 리팩토링 정본** | [`docs/database-table-refactoring.md`](database-table-refactoring.md) | Ambler·Sadalage 6대 범주, Expand-Migrate-Contract, 엔진별 락-안전 DDL 및 검증 게이트 |
| **실습 진행 안내** | [`PRACTICE_GUIDE.md`](../PRACTICE_GUIDE.md) | 학습자용 실행·테스트·스켈레톤 복원·역추적·스니펫 6단계 명령 |
| **프로젝트 구조 원문** | [`PROJECT_STRUCTURE.md`](../PROJECT_STRUCTURE.md) | `doctree scaffold handcrafted` 기준 6대 디렉터리 규격 요약 |
| **사실 원장 (JSON)** | [`docs/docsync/facts.v1.json`](docsync/facts.v1.json) | `docsync` 오프라인 결정론 사실 원장 (`schema_version: 1`) |
| **증거 매니페스트 (JSON)** | [`docs/docsync/evidence.v1.json`](docsync/evidence.v1.json) | `facts.v1.json`의 `SHA-256` 해시 검증 매니페스트 |
| **라이선스** | [`LICENSE`](../LICENSE) | `GNU AGPL-3.0-only` 전문 |
