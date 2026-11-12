-- ---
-- title: test
-- description: '11_sql_recipes_data_analysis 책 04_매출_분석 장 04_02_01_cumulative_sales_and_moving_average 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: postgres
-- 검증 테스트 스크립트
SELECT COUNT(*) = 8 AS test_passed
FROM daily_sales;
