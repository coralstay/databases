-- ---
-- title: schema
-- description: '01_real_mysql_1 책 08_인덱스 장 08_03_01_b_tree_range_scan 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE IF NOT EXISTS employees (
    emp_no INT PRIMARY KEY,
    first_name VARCHAR(20) NOT NULL,
    last_name VARCHAR(20) NOT NULL,
    hire_date DATE NOT NULL,
    KEY idx_name (last_name, first_name)
) ENGINE=InnoDB;

INSERT INTO employees VALUES
(10001, 'Georgi', 'Facello', '1986-06-26'),
(10002, 'Bezalel', 'Simmel', '1985-11-21'),
(10003, 'Parto', 'Bamford', '1986-08-28'),
(10004, 'Chirstian', 'Koblick', '1986-12-01')
ON DUPLICATE KEY UPDATE first_name=VALUES(first_name);
