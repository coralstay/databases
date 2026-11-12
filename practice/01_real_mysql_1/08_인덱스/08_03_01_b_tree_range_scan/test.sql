-- ---
-- title: test
-- description: '01_real_mysql_1 책 08_인덱스 장 08_03_01_b_tree_range_scan 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- 검증 테스트 스크립트
-- 검증: 조건에 부합하는 사원이 2명(Bamford, Facello)인지 단언
SELECT COUNT(*) = 2 AS test_passed
FROM employees
WHERE last_name BETWEEN 'Bamford' AND 'Facello';
