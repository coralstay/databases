-- ---
-- title: test
-- description: '12_learning_sql 책 09_서브쿼리 장 09_03_01_correlated_subquery_filter 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- 검증 테스트 스크립트
SELECT COUNT(*) = 3 AS test_passed
FROM staff_members s
WHERE s.salary = (
    SELECT MAX(sub.salary)
    FROM staff_members sub
    WHERE sub.dept_id = s.dept_id
);
