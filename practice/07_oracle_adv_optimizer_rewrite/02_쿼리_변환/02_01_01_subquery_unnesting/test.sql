-- ---
-- title: test
-- description: '07_oracle_adv_optimizer_rewrite 책 02_쿼리_변환 장 02_01_01_subquery_unnesting 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- 검증 테스트 스크립트
SELECT COUNT(*) = 1 AS test_passed
FROM customers c
WHERE c.city = '서울'
  AND EXISTS (
      SELECT 1 
      FROM contracts k 
      WHERE k.cust_id = c.cust_id AND k.contract_amount >= 3000000
  );
