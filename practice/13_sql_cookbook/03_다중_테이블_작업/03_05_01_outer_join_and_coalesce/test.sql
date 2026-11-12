-- ---
-- title: test
-- description: '13_sql_cookbook 책 03_다중_테이블_작업 장 03_05_01_outer_join_and_coalesce 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: multi
-- 검증 테스트 스크립트
SELECT COUNT(*) = 2 AS test_passed
FROM dept d
LEFT JOIN emp e ON d.deptno = e.deptno
WHERE e.empno IS NULL;
