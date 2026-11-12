-- ---
-- title: schema
-- description: '01_real_mysql_1 책 09_옵티마이저와_힌트 장 09_04_01_optimizer_hints_join_order 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE IF NOT EXISTS opt_users (
    user_id INT PRIMARY KEY,
    name VARCHAR(20),
    level INT,
    KEY idx_level (level)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS opt_orders (
    order_id INT PRIMARY KEY,
    user_id INT,
    amount INT,
    KEY idx_user (user_id)
) ENGINE=InnoDB;

INSERT INTO opt_users VALUES (1, 'UserA', 1), (2, 'UserB', 2);
INSERT INTO opt_orders VALUES (101, 1, 5000), (102, 1, 3000);
