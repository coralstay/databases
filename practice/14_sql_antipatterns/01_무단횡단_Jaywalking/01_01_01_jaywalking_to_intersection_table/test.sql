-- ---
-- title: test
-- description: '14_sql_antipatterns 책 01_무단횡단_Jaywalking 장 01_01_01_jaywalking_to_intersection_table 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: postgres
-- 검증 테스트 스크립트
SELECT COUNT(*) = 2 AS test_passed
FROM bugs b
JOIN bug_tags bt ON b.bug_id = bt.bug_id
JOIN tags t ON bt.tag_id = t.tag_id
WHERE t.tag_name = '긴급';
