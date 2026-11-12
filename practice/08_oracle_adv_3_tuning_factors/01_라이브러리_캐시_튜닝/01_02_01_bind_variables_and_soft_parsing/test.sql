-- ---
-- title: test
-- description: '08_oracle_adv_3_tuning_factors 책 01_라이브러리_캐시_튜닝 장 01_02_01_bind_variables_and_soft_parsing 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- 검증 테스트 스크립트
SELECT COUNT(*) = 2 AS test_passed
FROM member_profiles
WHERE level_code = 'A';
