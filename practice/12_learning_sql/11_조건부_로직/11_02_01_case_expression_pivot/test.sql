-- ---
-- title: test
-- description: '12_learning_sql 책 11_조건부_로직 장 11_02_01_case_expression_pivot 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- 검증 테스트 스크립트
SELECT COUNT(*) = 2 AS test_passed
FROM quarterly_sales
GROUP BY rep_name;
