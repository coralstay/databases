-- ---
-- title: test
-- description: '14_sql_antipatterns 책 13_공포의_알수없음_NULL 장 13_01_01_null_safe_comparison_coalesce 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: postgres
-- 검증 테스트 스크립트
SELECT COUNT(*) = 2 AS test_passed
FROM inventory_items
WHERE stock_qty IS DISTINCT FROM 0;
