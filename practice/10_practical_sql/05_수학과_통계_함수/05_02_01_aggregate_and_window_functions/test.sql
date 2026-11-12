-- ---
-- title: test
-- description: '10_practical_sql 책 05_수학과_통계_함수 장 05_02_01_aggregate_and_window_functions 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: postgres
-- 검증 테스트 스크립트
SELECT COUNT(*) = 6 AS test_passed
FROM teachers;
