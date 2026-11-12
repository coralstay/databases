-- ---
-- title: schema
-- description: '12_learning_sql 책 09_서브쿼리 장 09_03_01_correlated_subquery_filter 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE IF NOT EXISTS staff_members (
    emp_id INT PRIMARY KEY,
    emp_name VARCHAR(30) NOT NULL,
    dept_id INT NOT NULL,
    salary DECIMAL(10,2) NOT NULL
) ENGINE=InnoDB;

INSERT INTO staff_members VALUES
(1, 'Alice', 10, 6000.00),
(2, 'Bob', 10, 7500.00),
(3, 'Charlie', 20, 5000.00),
(4, 'David', 20, 8000.00),
(5, 'Eva', 20, 8000.00)
ON DUPLICATE KEY UPDATE salary=VALUES(salary);
