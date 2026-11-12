-- ---
-- title: test
-- description: '06_oracle_adv_sort_partition 책 01_소트_튜닝 장 01_03_01_top_n_sort_order_by_stopkey 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- 검증 테스트 스크립트
SELECT COUNT(*) = 2 AS test_passed
FROM (
    SELECT post_id, title
    FROM board_post
    WHERE board_id = 10
    ORDER BY reg_date DESC
)
WHERE ROWNUM <= 2;
