-- ---
-- title: schema
-- description: '03_friendly_sql_tuning 책 01_SQL_처리과정과_IO 장 01_01_01_sql_parsing_and_optimization 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE customer_info (
    cust_id NUMBER PRIMARY KEY,
    cust_name VARCHAR2(30),
    join_date DATE,
    credit_limit NUMBER
);

INSERT INTO customer_info VALUES (1, '홍길동', TO_DATE('2024-01-01', 'YYYY-MM-DD'), 5000000);
INSERT INTO customer_info VALUES (2, '이순신', TO_DATE('2025-06-15', 'YYYY-MM-DD'), 10000000);
INSERT INTO customer_info VALUES (3, '강감찬', TO_DATE('2026-03-20', 'YYYY-MM-DD'), 3000000);
COMMIT;
