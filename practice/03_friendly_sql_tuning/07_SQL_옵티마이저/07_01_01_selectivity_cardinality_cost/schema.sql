-- ---
-- title: schema
-- description: '03_friendly_sql_tuning 책 07_SQL_옵티마이저 장 07_01_01_selectivity_cardinality_cost 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE member_ranks (
    mem_id NUMBER PRIMARY KEY,
    mem_grade VARCHAR2(10),
    points NUMBER
);

INSERT INTO member_ranks VALUES (1, 'GOLD', 1000);
INSERT INTO member_ranks VALUES (2, 'GOLD', 1500);
INSERT INTO member_ranks VALUES (3, 'SILVER', 500);
INSERT INTO member_ranks VALUES (4, 'BRONZE', 100);
COMMIT;
