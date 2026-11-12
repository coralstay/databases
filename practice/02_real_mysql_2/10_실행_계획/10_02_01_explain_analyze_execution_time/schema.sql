-- ---
-- title: schema
-- description: '02_real_mysql_2 책 10_실행_계획 장 10_02_01_explain_analyze_execution_time 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE IF NOT EXISTS orders (
    order_id INT PRIMARY KEY AUTO_INCREMENT,
    customer_id INT NOT NULL,
    order_date DATE NOT NULL,
    total_amount DECIMAL(10,2) NOT NULL,
    KEY idx_cust_date (customer_id, order_date)
) ENGINE=InnoDB;

INSERT INTO orders (customer_id, order_date, total_amount) VALUES
(101, '2026-01-01', 150.00),
(101, '2026-01-15', 200.00),
(102, '2026-02-01', 350.00),
(103, '2026-02-10', 90.00);
