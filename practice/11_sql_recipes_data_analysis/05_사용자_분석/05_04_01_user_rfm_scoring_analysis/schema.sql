-- ---
-- title: schema
-- description: '11_sql_recipes_data_analysis 책 05_사용자_분석 장 05_04_01_user_rfm_scoring_analysis 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: postgres
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE IF NOT EXISTS customer_orders (
    order_id SERIAL PRIMARY KEY,
    user_id INT,
    order_date DATE,
    amount INT
);

TRUNCATE TABLE customer_orders;
INSERT INTO customer_orders (user_id, order_date, amount) VALUES
(101, '2026-10-20', 150000),
(101, '2026-10-23', 80000),
(102, '2026-09-10', 50000),
(103, '2026-10-22', 450000),
(103, '2026-10-24', 320000);
