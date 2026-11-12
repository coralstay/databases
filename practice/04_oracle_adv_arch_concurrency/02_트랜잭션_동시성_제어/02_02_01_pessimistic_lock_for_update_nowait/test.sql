-- ---
-- title: test
-- description: '04_oracle_adv_arch_concurrency 책 02_트랜잭션_동시성_제어 장 02_02_01_pessimistic_lock_for_update_nowait 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- 검증 테스트 스크립트
SELECT COUNT(*) = 1 AS test_passed
FROM account_balance
WHERE acc_no = 'ACC1001';
