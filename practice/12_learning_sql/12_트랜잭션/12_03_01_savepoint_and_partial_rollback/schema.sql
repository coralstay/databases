-- ---
-- title: schema
-- description: '12_learning_sql 책 12_트랜잭션 장 12_03_01_savepoint_and_partial_rollback 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE IF NOT EXISTS bank_ledger (
    entry_id INT PRIMARY KEY,
    memo VARCHAR(50),
    amount INT
) ENGINE=InnoDB;

TRUNCATE TABLE bank_ledger;
