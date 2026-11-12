-- ---
-- title: schema
-- description: '03_friendly_sql_tuning 책 05_소트_튜닝 장 05_02_01_union_vs_union_all_sort_elimination 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE payment_card (
    pay_id NUMBER PRIMARY KEY,
    pay_amount NUMBER,
    pay_date DATE
);

CREATE TABLE payment_bank (
    pay_id NUMBER PRIMARY KEY,
    pay_amount NUMBER,
    pay_date DATE
);

INSERT INTO payment_card VALUES (1, 50000, TO_DATE('2026-10-01', 'YYYY-MM-DD'));
INSERT INTO payment_card VALUES (2, 70000, TO_DATE('2026-10-02', 'YYYY-MM-DD'));
INSERT INTO payment_bank VALUES (101, 120000, TO_DATE('2026-10-01', 'YYYY-MM-DD'));
COMMIT;
