-- ---
-- title: schema
-- description: '03_friendly_sql_tuning 책 06_DML_튜닝 장 06_02_02_direct_path_insert_tuning 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE sales_archive (
    sale_id NUMBER PRIMARY KEY,
    amount NUMBER,
    sale_date DATE
);

CREATE TABLE sales_staging (
    sale_id NUMBER,
    amount NUMBER,
    sale_date DATE
);

INSERT INTO sales_staging VALUES (101, 15000, SYSDATE);
INSERT INTO sales_staging VALUES (102, 25000, SYSDATE);
COMMIT;
