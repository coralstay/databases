-- ---
-- title: test
-- description: '01_real_mysql_1 책 05_트랜잭션과_잠금 장 05_02_03_user_level_named_lock 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- 검증 테스트 스크립트
SELECT GET_LOCK('test_lock', 1) = 1 AS test_passed;
SELECT RELEASE_LOCK('test_lock');
