-- ---
-- title: schema
-- description: '10_practical_sql 책 05_수학과_통계_함수 장 05_02_01_aggregate_and_window_functions 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: postgres
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE IF NOT EXISTS teachers (
    id SERIAL PRIMARY KEY,
    first_name VARCHAR(25),
    last_name VARCHAR(50),
    school VARCHAR(50),
    hire_date DATE,
    salary NUMERIC
);

TRUNCATE TABLE teachers;
INSERT INTO teachers (first_name, last_name, school, hire_date, salary) VALUES
('Janet', 'Smith', 'F.D. Roosevelt HS', '2011-10-30', 36200),
('Lee', 'Reynolds', 'F.D. Roosevelt HS', '1993-05-22', 65000),
('Samuel', 'Cole', 'Myers Middle School', '2005-08-01', 43500),
('Samantha', 'Bush', 'Myers Middle School', '2011-10-30', 56200),
('Betty', 'Diaz', 'Myers Middle School', '2005-08-30', 41400),
('Kathleen', 'Roush', 'F.D. Roosevelt HS', '2010-10-22', 38500);
