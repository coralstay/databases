-- ---
-- title: test
-- description: '14_sql_antipatterns 책 02_순진한_트리_Naive_Trees 장 02_01_01_closure_table_hierarchical_solution 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: postgres
-- 검증 테스트 스크립트
SELECT COUNT(*) = 2 AS test_passed
FROM comments c
JOIN comment_tree_paths p ON c.comment_id = p.descendant_id
WHERE p.ancestor_id = 1 AND p.path_length > 0;
