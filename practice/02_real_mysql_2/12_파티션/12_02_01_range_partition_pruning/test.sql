-- ---
-- title: test
-- description: '02_real_mysql_2 책 12_파티션 장 12_02_01_range_partition_pruning 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- 검증 테스트 스크립트
SELECT COUNT(*) = 1 AS test_passed
FROM sales_history
WHERE sale_date BETWEEN '2026-01-01' AND '2026-12-31';
