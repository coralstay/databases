-- ---
-- title: test
-- description: '03_friendly_sql_tuning 책 02_인덱스_기본 장 02_02_01_index_column_modification_invalidation 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- 검증 테스트 스크립트
SELECT COUNT(*) = 2 AS test_passed
FROM contracts_basic
WHERE contract_date >= TO_DATE('2026-01-01', 'YYYY-MM-DD')
  AND contract_date <  TO_DATE('2027-01-01', 'YYYY-MM-DD');
