-- ---
-- title: schema
-- description: '14_sql_antipatterns 책 13_공포의_알수없음_NULL 장 13_01_01_null_safe_comparison_coalesce 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: postgres
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE IF NOT EXISTS inventory_items (
    item_id SERIAL PRIMARY KEY,
    item_name VARCHAR(30),
    stock_qty INT
);

TRUNCATE TABLE inventory_items;
INSERT INTO inventory_items (item_name, stock_qty) VALUES
('노트북', 10),
('마우스', 0),
('키보드', NULL); -- 재고 미확인(NULL)
