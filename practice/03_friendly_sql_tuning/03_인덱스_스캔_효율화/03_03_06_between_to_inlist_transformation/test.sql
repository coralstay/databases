-- ---
-- title: test
-- description: '03_friendly_sql_tuning 책 03_인덱스_스캔_효율화 장 03_03_06_between_to_inlist_transformation 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- 검증 테스트 스크립트
SELECT COUNT(*) = 1 AS test_passed
FROM online_sales
WHERE media_code IN ('01', '02') AND sale_date = '20261020';
