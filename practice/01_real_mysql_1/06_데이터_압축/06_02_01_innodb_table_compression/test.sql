-- ---
-- title: test
-- description: '01_real_mysql_1 책 06_데이터_압축 장 06_02_01_innodb_table_compression 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- 검증 테스트 스크립트
SELECT COUNT(*) = 1 AS test_passed 
FROM information_schema.tables 
WHERE table_name = 'compressed_log' AND row_format = 'Compressed';
