-- ---
-- title: test
-- description: '01_real_mysql_1 책 09_옵티마이저와_힌트 장 09_04_01_optimizer_hints_join_order 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- 검증 테스트 스크립트
SELECT COUNT(*) = 2 AS test_passed
FROM opt_users u
JOIN opt_orders o ON u.user_id = o.user_id
WHERE u.level = 1;
