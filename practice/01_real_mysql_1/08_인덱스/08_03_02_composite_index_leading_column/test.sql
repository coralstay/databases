-- ---
-- title: test
-- description: '01_real_mysql_1 책 08_인덱스 장 08_03_02_composite_index_leading_column 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- 검증 테스트 스크립트
SELECT COUNT(*) = 1 AS test_passed
FROM dept_emp
WHERE dept_no = 'd001' AND emp_no >= 10002;
