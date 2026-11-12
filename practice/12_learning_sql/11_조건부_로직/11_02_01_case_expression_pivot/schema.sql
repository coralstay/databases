-- ---
-- title: schema
-- description: '12_learning_sql 책 11_조건부_로직 장 11_02_01_case_expression_pivot 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE IF NOT EXISTS quarterly_sales (
    rep_name VARCHAR(20),
    quarter_num INT,
    sales_amount INT
) ENGINE=InnoDB;

TRUNCATE TABLE quarterly_sales;
INSERT INTO quarterly_sales VALUES
('Kim', 1, 1500),
('Kim', 2, 2000),
('Lee', 1, 1800),
('Lee', 2, 1200);
