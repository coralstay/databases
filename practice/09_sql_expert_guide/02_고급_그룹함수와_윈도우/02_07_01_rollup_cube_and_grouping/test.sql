-- ---
-- title: test
-- description: '09_sql_expert_guide 책 02_고급_그룹함수와_윈도우 장 02_07_01_rollup_cube_and_grouping 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- 검증 테스트 스크립트
SELECT COUNT(*) = 7 AS test_passed
FROM (
    SELECT branch_name, product_cat
    FROM branch_revenue
    GROUP BY ROLLUP(branch_name, product_cat)
);
