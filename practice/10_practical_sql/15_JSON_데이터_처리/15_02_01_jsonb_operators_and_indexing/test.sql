-- ---
-- title: test
-- description: '10_practical_sql 책 15_JSON_데이터_처리 장 15_02_01_jsonb_operators_and_indexing 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: postgres
-- 검증 테스트 스크립트
SELECT COUNT(*) = 2 AS test_passed
FROM user_events
WHERE payload @> '{"action": "login"}';
