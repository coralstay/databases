-- ---
-- title: schema
-- description: '03_friendly_sql_tuning 책 02_인덱스_기본 장 02_02_01_index_column_modification_invalidation 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE contracts_basic (
    contract_id NUMBER PRIMARY KEY,
    contract_no VARCHAR2(20),
    contract_date DATE,
    fee NUMBER
);

CREATE INDEX idx_contract_date ON contracts_basic (contract_date);

INSERT INTO contracts_basic VALUES (1, 'CN-2026-001', TO_DATE('2026-03-15', 'YYYY-MM-DD'), 50000);
INSERT INTO contracts_basic VALUES (2, 'CN-2026-002', TO_DATE('2026-07-20', 'YYYY-MM-DD'), 80000);
INSERT INTO contracts_basic VALUES (3, 'CN-2025-099', TO_DATE('2025-11-10', 'YYYY-MM-DD'), 45000);
COMMIT;
