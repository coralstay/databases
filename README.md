---
title: databases
description: 데이터베이스 및 SQL 원서 코퍼스 18종을 실행·검증 가능한 수련 과제(Kata)로 전환하는 freeride 핸드크래프트 학습 트랙
authors: [coralstay, ai-antigravity]
license: AGPL-3.0-only
status: draft
created_date: '2026-12-19'
updated_date: '2026-12-19'
---

# databases

- **소개**: `PostgreSQL`·`MySQL`·`Oracle`·`SQLite`·`DuckDB`·`MongoDB` 및 Structured Query Language (구조화 질의어, `SQL`) 원서 코퍼스를 스키마·쿼리·실행 계획 검증이 가능한 수련 과제(`Kata`)로 전환·축적하는 [`freeride`](https://github.com/coralstay/freeride) 핸드크래프트 학습 트랙 저장소입니다.
- **실측 · 특징**: 원서 코퍼스 `18`종(`contents/`)과 연결 오픈소스 `6`종(`.opensource/BOOK_OSS_MAP.json`)을 매핑하며, 공통 실습 스크립트 `6`종(`scripts/*.sh`)과 품질·변이 테스트 스위트 `6`종(`tests/test_*.py`)을 포함합니다.
- **트랙 · 실습 실행**: [`PRACTICE_GUIDE.md`](PRACTICE_GUIDE.md) · [`./scripts/help.sh`](scripts/help.sh) · [`./scripts/run.sh`](scripts/run.sh) · [`./scripts/test.sh`](scripts/test.sh)
- **규격 · 문서 지도**: [트랙 · 미러링 규격 (`docs/track-spec.md`)](docs/track-spec.md) · [전체 문서 색인 (`docs/README.md`)](docs/README.md) · [프로젝트 구조 (`PROJECT_STRUCTURE.md`)](PROJECT_STRUCTURE.md)
- **검증 · 출처**: [참고 자료 및 출처 (`references/README.md`)](references/README.md) · [사실 원장 (`facts.v1.json`)](docs/docsync/facts.v1.json) · [증거 매니페스트 (`evidence.v1.json`)](docs/docsync/evidence.v1.json)

## 1. 핵심 구조

```text
contents/ (<도서명>/, 18종 원서 PDF · .gitignore 격리)
   │  1:1 미러링 (doctree 전사·파싱)
   ▼
content_data/ (<도서명>/index.json · *-Npage.txt · assets/)
   │  4대 표준 실습 패키지 생성
   ▼
practice/ (<도서명>/<장>/<절>/README.md · PITFALLS.md · main.* · test.* · .skeleton/)
   │
   ├── scripts/run.sh · test.sh · reset.sh  ──► 실행 · 채점 · 원자적 스켈레톤 복원
   └── scripts/locate.sh · snippets.sh      ──► 원문 역추적 · @snippet 추출
```

| 구성 요소 | 담당 | 역할 |
| :--- | :--- | :--- |
| **`freeride` 수련 트랙 (`databases`)** | 본 저장소 | 6대 표준 디렉터리(`contents/`, `content_data/`, `practice/`, `scripts/`, `tips/`, `.opensource/`) 및 실행·검증 스크립트 유지 |
| **`doctree` 툴체인** | [`coralstay/doctree`](https://github.com/coralstay/doctree) | 원본 도서 스냅샷·전사·스캐폴딩·스니펫 검증 자동화 |
| **상위 거시 목표** | [`coralstay/coralstay`](https://github.com/coralstay/coralstay) | 지식의 코드화 실험(`실험 1`) 총괄 |

## 2. 저장소 구조

```text
databases/
├── .docsync.json            # docsync v2 선언적 매니페스트 (project_type: learning_track)
├── .doctree-track.yaml      # 트랙 메타데이터 (target_lang: sql, content_langs: [sql, javascript])
├── .tool-versions           # python 3.14.11, sqlfluff 4.3.0, podman v6.1.4, docker-compose v5.6.1
├── .opensource/             # 도서-오픈소스 매니페스트(BOOK_OSS_MAP.json) 및 8종 심볼릭 링크
├── contents/                # 18종 원서 PDF 보관 (.gitignore 격리)
├── content_data/            # contents/ 1:1 미러링 페이지별 중간 표현 (.gitignore 격리)
├── practice/                # 4대 표준 실습 패키지 및 .skeleton/
├── scripts/                 # help.sh · run.sh · test.sh · reset.sh · locate.sh · snippets.sh
├── tests/                   # 스크립트 멱등성·경계 계약·변이·상태기반 모델 테스트
├── tips/                    # @snippet 레지스트리 및 마크다운 요약
├── docs/                    # 트랙 미러링 규격, 전체 문서 색인, docsync 사실·증거 원장
└── references/              # 18종 대상 도서·연결 오픈소스·적용 표준 출처 목록
```

## 3. 빠른 시작

```bash
./scripts/help.sh
./scripts/run.sh practice/<도서명>/<장>/<절>
./scripts/test.sh practice/<도서명>/<장>/<절>
./scripts/reset.sh practice/<도서명>/<장>/<절>
./scripts/locate.sh <키워드>
./scripts/snippets.sh
```

## 4. 문서 지도

| 구분 | 문서 | 내용 |
| :--- | :--- | :--- |
| **트랙 규격** | [`docs/track-spec.md`](docs/track-spec.md) | 6대 디렉터리 1:1 미러링 규격과 공통 스크립트 6종 계약 |
| **전체 색인** | [`docs/README.md`](docs/README.md) | 저장소 내 모든 설계·실습·검증 문서와 생성 산출물 색인 |
| **참고 출처** | [`references/README.md`](references/README.md) | 18종 도서 코퍼스, 연결 오픈소스 8종, 적용 국제·보안 표준 |
| **실습 안내** | [`PRACTICE_GUIDE.md`](PRACTICE_GUIDE.md) | 학습자용 실행·채점·복원·역추적·스니펫 6단계 명령 |
| **구조 원문** | [`PROJECT_STRUCTURE.md`](PROJECT_STRUCTURE.md) | `doctree scaffold handcrafted` 기준 표준 디렉터리 규격 |
| **검증 원장** | [`docs/docsync/facts.v1.json`](docs/docsync/facts.v1.json) | `docsync` 오프라인 결정론 사실 원장 및 [`evidence.v1.json`](docs/docsync/evidence.v1.json) |

## 5. 적용 경계 및 라이선스

- **격리 경계**: 원서 PDF(`contents/`), 중간 표현(`content_data/`), 읽기 전용 가이드(`practice/**/README.md`, `.skeleton/`, `assets/`)는 `.gitignore`로 격리하며 저작권 원문은 저장소에 포함하지 않습니다.
- **미검증 경계**: 현재 저장소에는 원시 테스트 수집기(`raw_collectors`)가 연결되어 있지 않아 `facts.v1.json`의 `snapshots`는 비어 있으며, 외부 데이터베이스 서버 기동 검증은 개별 컨테이너 구성 이후 수행합니다.
- **라이선스**: 저장소 내 직접 작성한 코드와 문서는 [`LICENSE`](LICENSE)(`AGPL-3.0-only`)를 따릅니다.
