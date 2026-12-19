---
title: databases-track-spec
description: databases 수련 트랙의 1:1 디렉터리 미러링 규격, 도서-오픈소스 바인딩, 스크립트 실행 계약
authors: [coralstay, ai-antigravity]
license: AGPL-3.0-only
status: draft
created_date: '2026-12-19'
updated_date: '2026-12-19'
---

# databases 트랙 · 미러링 규격

<!-- [왜] 원본 도서 파일(contents/), 파싱 중간 표현(content_data/), 수련 과제(practice/)와 공통 실행 스크립트(scripts/) 간의 1:1 미러링 규칙과 쓰기 경계를 단일 문서로 고정한다. -->
<!-- [동작] 트랙 메타데이터(.doctree-track.yaml), 6개 표준 디렉터리 계층, 실습 스크립트 6종의 입출력·보안 경계를 명세한다. -->
<!-- [확인] python3 -m unittest discover -s tests(스크립트 멱등성·경계 계약)와 ~/githubs/bin/docsync check . --strict 통과로 확인한다. -->
<!-- [한계] 이 문서는 현재 트랙 뼈대 및 공통 스크립트 규격만 기술하며, 개별 도서의 스키마·수련 과제 구현은 doctree 후속 파이프라인에 의존한다. -->

## 1. 트랙 메타데이터 및 계열 경계

- **트랙 식별자**: `.doctree-track.yaml` 기준 `track: databases`, `target_lang: sql`, `content_langs: [sql, javascript]`
- **런타임 도구 선언**: `.tool-versions` 기준 `python 3.14.11`, `sqlfluff 4.3.0`, `podman v6.1.4`, `docker-compose v5.6.1`
- **계열 분리**: 이 저장소는 `freeride` 수련 트랙 계열에 속하며, 원본 도서 스냅샷·전사·스캐폴딩·검증 자동화는 `doctree` 툴체인이 담당한다.

## 2. 6개 표준 디렉터리 1:1 미러링 규격

`doctree scaffold handcrafted` 및 [`PROJECT_STRUCTURE.md`](../PROJECT_STRUCTURE.md)가 유지하는 표준 디렉터리 계층은 다음과 같다.

| 디렉터리 | 역할 | 추적 · 격리 경계 |
| :--- | :--- | :--- |
| `contents/` | 구글 드라이브에서 동기화한 18종 원서 PDF 및 전처리 중간 산출물(`page_NNNN.ocr.txt`·`vlm.txt`·`md`) | `.gitignore` 격리 대상 |
| `content_data/` | `contents/<도서명>/`를 1:1로 미러링한 페이지별 Intermediate Representation (중간 표현) 텍스트·자산(`index.json`, `*-Npage.txt`, `assets/*.png`, `*.svg`) | `.gitignore` 격리 대상 |
| `practice/` | `<도서명>/<장>/<절>/` 4대 표준 실습 패키지(`README.md`, `PITFALLS.md`, `main.*`, `test.*`) 및 `.skeleton/` | `README.md`, `assets/`, `.skeleton/` 격리 |
| `scripts/` | 공통 실습 실행(`run.sh`)·검증(`test.sh`)·초기화(`reset.sh`)·역추적(`locate.sh`)·스니펫(`snippets.sh`)·도움말(`help.sh`) 6종 | 저장소 추적 대상 |
| `tips/` | `[[snippet]]` / `@snippet` 마커 기반 스니펫 레지스트리(`snippets_registry.json`), 대시보드(`snippets.md`), 원고(`posts/`) | 스니펫 추출 산출물 |
| `.opensource/` | 도서별 참조 오픈소스 매니페스트(`BOOK_OSS_MAP.json`, `MANIFEST.json`) 및 8개 심볼릭 링크(`postgres`, `mysql-server`, `sqlite`, `sqlite-doc`, `mongo`, `sqlfluff`, `podman`, `docker-compose`) | 참조 전용 링크 |

## 3. 공통 스크립트 6종 실행 계약

실습 단계별 상세 명령은 [`PRACTICE_GUIDE.md`](../PRACTICE_GUIDE.md)를 따른다.

1. `./scripts/help.sh`: 치트시트 출력 (`-h/--help`, `-V/--version`, 미지원 인자 종료 코드 `2`)
2. `./scripts/run.sh <실습_폴더_또는_파일>`: `Python`, `C/C++`, `Java`, `TypeScript/JavaScript`, `Shell`, `SQL` 단일 진입점 실행
3. `./scripts/test.sh <실습_폴더_또는_파일>`: 확장자별 단위 테스트 실행 (`SQL`은 문자열 리터럴·중첩 블록 주석 제거 후 핵심 키워드 단어 경계 검사)
4. `./scripts/reset.sh <실습_폴더>`: `.skeleton/` 최상위 일반 파일을 원자 교체(`O_NOFOLLOW`·하드링크·`*.bak` 차단)로 복원
5. `./scripts/locate.sh [--tree | <키워드> | -- <리터럴>]`: `practice/`·`content_data/` 결정론적 고정 문자열 탐색
6. `./scripts/snippets.sh`: `doctree` CLI 위임 또는 오프라인 `practice/`·`tips/` `@snippet` 조회
