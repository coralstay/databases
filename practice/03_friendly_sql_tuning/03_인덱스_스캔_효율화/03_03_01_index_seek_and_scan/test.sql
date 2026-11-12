-- ---
-- title: test
-- description: '03_friendly_sql_tuning 책 03_인덱스_스캔_효율화 장 03_03_01_index_seek_and_scan 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- 검증 테스트 스크립트
SELECT COUNT(*) AS cnt
FROM emp_tune
WHERE deptno = 30 AND sal >= 1500;
-- 1건 (ALLEN) 반환 검증
