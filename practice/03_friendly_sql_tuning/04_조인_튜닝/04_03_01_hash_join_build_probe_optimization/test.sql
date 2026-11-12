-- ---
-- title: test
-- description: '03_friendly_sql_tuning 책 04_조인_튜닝 장 04_03_01_hash_join_build_probe_optimization 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- 검증 테스트 스크립트
SELECT COUNT(*) = 2 AS test_passed
FROM supplier s
JOIN line_item l ON s.supp_id = l.supp_id
WHERE s.region = '수원';
