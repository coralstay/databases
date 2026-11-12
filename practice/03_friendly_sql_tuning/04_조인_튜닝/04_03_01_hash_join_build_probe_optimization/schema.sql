-- ---
-- title: schema
-- description: '03_friendly_sql_tuning 책 04_조인_튜닝 장 04_03_01_hash_join_build_probe_optimization 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE supplier (
    supp_id NUMBER PRIMARY KEY,
    supp_name VARCHAR2(30),
    region VARCHAR2(10)
);

CREATE TABLE line_item (
    item_id NUMBER PRIMARY KEY,
    supp_id NUMBER,
    qty NUMBER,
    price NUMBER
);

INSERT INTO supplier VALUES (1, '삼성전자', '수원');
INSERT INTO supplier VALUES (2, 'SK하이닉스', '이천');

INSERT INTO line_item VALUES (1001, 1, 50, 100000);
INSERT INTO line_item VALUES (1002, 1, 30, 200000);
INSERT INTO line_item VALUES (1003, 2, 20, 150000);
COMMIT;
