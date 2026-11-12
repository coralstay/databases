-- ---
-- title: schema
-- description: '01_real_mysql_1 책 08_인덱스 장 08_03_04_covering_index_optimization 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE IF NOT EXISTS salaries (
    emp_no INT NOT NULL,
    salary INT NOT NULL,
    from_date DATE NOT NULL,
    to_date DATE NOT NULL,
    KEY idx_emp_salary (emp_no, salary)
) ENGINE=InnoDB;

INSERT INTO salaries VALUES
(10001, 60117, '1986-06-26', '1987-06-26'),
(10001, 62102, '1987-06-26', '1988-06-25'),
(10002, 72527, '1996-08-03', '1997-08-03')
ON DUPLICATE KEY UPDATE salary=VALUES(salary);
