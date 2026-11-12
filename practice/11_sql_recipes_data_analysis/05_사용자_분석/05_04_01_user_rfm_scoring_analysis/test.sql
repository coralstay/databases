-- ---
-- title: test
-- description: '11_sql_recipes_data_analysis 책 05_사용자_분석 장 05_04_01_user_rfm_scoring_analysis 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: postgres
-- 검증 테스트 스크립트
SELECT COUNT(*) = 3 AS test_passed
FROM (SELECT user_id FROM customer_orders GROUP BY user_id);
