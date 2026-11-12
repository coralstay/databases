-- ---
-- title: test
-- description: '03_friendly_sql_tuning 책 04_조인_튜닝 장 04_01_01_nl_join_mechanism_and_driving 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- 검증 테스트 스크립트
SELECT COUNT(*) = 2 AS test_passed
FROM tbl_department d
JOIN tbl_employee e ON d.dept_id = e.dept_id
WHERE d.loc = '판교';
