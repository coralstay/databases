-- ---
-- title: test
-- description: '03_friendly_sql_tuning 책 05_소트_튜닝 장 05_02_01_union_vs_union_all_sort_elimination 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- 검증 테스트 스크립트
SELECT COUNT(*) = 3 AS test_passed
FROM (
    SELECT pay_id FROM payment_card
    UNION ALL
    SELECT pay_id FROM payment_bank
);
