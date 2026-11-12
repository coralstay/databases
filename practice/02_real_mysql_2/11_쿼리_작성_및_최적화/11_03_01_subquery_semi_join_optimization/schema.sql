-- ---
-- title: schema
-- description: '02_real_mysql_2 책 11_쿼리_작성_및_최적화 장 11_03_01_subquery_semi_join_optimization 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE IF NOT EXISTS store_departments (
    dept_id INT PRIMARY KEY,
    dept_name VARCHAR(30)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS store_staff (
    staff_id INT PRIMARY KEY,
    dept_id INT,
    name VARCHAR(30),
    KEY idx_dept (dept_id)
) ENGINE=InnoDB;

INSERT INTO store_departments VALUES (1, '경영'), (2, '기술'), (3, '영업');
INSERT INTO store_staff VALUES (101, 2, 'Dev1'), (102, 2, 'Dev2');
