-- ---
-- title: test
-- description: '03_friendly_sql_tuning 책 06_DML_튜닝 장 06_02_02_direct_path_insert_tuning 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- 검증 테스트 스크립트
SELECT COUNT(*) = 2 AS test_passed
FROM sales_archive;
