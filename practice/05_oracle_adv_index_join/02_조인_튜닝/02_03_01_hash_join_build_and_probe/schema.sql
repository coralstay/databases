-- ---
-- title: schema
-- description: '05_oracle_adv_index_join 책 02_조인_튜닝 장 02_03_01_hash_join_build_and_probe 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE departments (
    dept_id NUMBER PRIMARY KEY,
    dept_name VARCHAR2(30)
);

CREATE TABLE employees_large (
    emp_id NUMBER PRIMARY KEY,
    emp_name VARCHAR2(30),
    dept_id NUMBER,
    salary NUMBER
);

INSERT INTO departments VALUES (10, '개발팀');
INSERT INTO departments VALUES (20, '인사팀');
INSERT INTO departments VALUES (30, '마케팅팀');

INSERT INTO employees_large VALUES (1, '김철수', 10, 5000);
INSERT INTO employees_large VALUES (2, '이영희', 10, 5500);
INSERT INTO employees_large VALUES (3, '박민수', 20, 4800);
COMMIT;
