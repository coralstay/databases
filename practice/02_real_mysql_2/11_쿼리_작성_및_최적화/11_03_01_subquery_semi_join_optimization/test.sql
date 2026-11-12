-- ---
-- title: test
-- description: '02_real_mysql_2 책 11_쿼리_작성_및_최적화 장 11_03_01_subquery_semi_join_optimization 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- 검증 테스트 스크립트
SELECT COUNT(*) = 1 AS test_passed
FROM store_departments d
WHERE dept_id IN (
    SELECT dept_id 
    FROM store_staff s 
    WHERE s.name LIKE 'Dev%'
);
