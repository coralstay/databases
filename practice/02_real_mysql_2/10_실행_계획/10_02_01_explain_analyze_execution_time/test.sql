-- ---
-- title: test
-- description: '02_real_mysql_2 책 10_실행_계획 장 10_02_01_explain_analyze_execution_time 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- 검증 테스트 스크립트
SELECT COUNT(*) = 2 AS test_passed
FROM orders
WHERE customer_id = 101 AND order_date >= '2026-01-01';
