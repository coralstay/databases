-- ---
-- title: test
-- description: '03_friendly_sql_tuning 책 01_SQL_처리과정과_IO 장 01_03_01_block_io_and_access_methods 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- 검증 테스트 스크립트
SELECT COUNT(*) = 3 AS test_passed
FROM (SELECT category FROM perf_benchmark GROUP BY category);
