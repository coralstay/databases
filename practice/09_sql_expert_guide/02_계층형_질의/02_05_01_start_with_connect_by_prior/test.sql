-- ---
-- title: test
-- description: '09_sql_expert_guide 책 02_계층형_질의 장 02_05_01_start_with_connect_by_prior 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- 검증 테스트 스크립트
SELECT COUNT(*) = 7 AS test_passed
FROM emp_hierarchy
START WITH mgr IS NULL
CONNECT BY PRIOR empno = mgr;
