-- ---
-- title: test
-- description: '05_oracle_adv_index_join 책 02_조인_튜닝 장 02_03_01_hash_join_build_and_probe 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- 검증 테스트 스크립트
SELECT COUNT(*) = 2 AS test_passed
FROM departments d
JOIN employees_large e ON d.dept_id = e.dept_id
WHERE d.dept_id = 10;
