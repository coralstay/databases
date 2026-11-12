-- ---
-- title: test
-- description: '03_friendly_sql_tuning 책 02_인덱스_기본 장 02_03_04_index_skip_scan_mechanism 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- 검증 테스트 스크립트
SELECT COUNT(*) = 2 AS test_passed
FROM employee_skip
WHERE salary >= 8000;
