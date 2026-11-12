-- ---
-- title: schema
-- description: '04_oracle_adv_arch_concurrency 책 02_트랜잭션_동시성_제어 장 02_02_01_pessimistic_lock_for_update_nowait 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE account_balance (
    acc_no VARCHAR2(10) PRIMARY KEY,
    owner_name VARCHAR2(20),
    balance NUMBER(12,2)
);

INSERT INTO account_balance VALUES ('ACC1001', '홍길동', 500000);
INSERT INTO account_balance VALUES ('ACC1002', '이순신', 1200000);
COMMIT;
