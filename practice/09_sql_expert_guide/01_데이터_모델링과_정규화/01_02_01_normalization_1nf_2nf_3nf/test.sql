-- ---
-- title: test
-- description: '09_sql_expert_guide 책 01_데이터_모델링과_정규화 장 01_02_01_normalization_1nf_2nf_3nf 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- 검증 테스트 스크립트
SELECT COUNT(*) = 3 AS test_passed
FROM student_profile s
JOIN student_major m ON s.major_id = m.major_id;
