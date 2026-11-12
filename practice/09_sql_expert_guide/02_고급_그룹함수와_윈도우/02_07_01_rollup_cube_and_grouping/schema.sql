-- ---
-- title: schema
-- description: '09_sql_expert_guide 책 02_고급_그룹함수와_윈도우 장 02_07_01_rollup_cube_and_grouping 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE branch_revenue (
    branch_name VARCHAR2(20),
    product_cat VARCHAR2(20),
    revenue NUMBER
);

INSERT INTO branch_revenue VALUES ('강남점', '노트북', 500);
INSERT INTO branch_revenue VALUES ('강남점', '스마트폰', 800);
INSERT INTO branch_revenue VALUES ('판교점', '노트북', 600);
INSERT INTO branch_revenue VALUES ('판교점', '스마트폰', 700);
COMMIT;
