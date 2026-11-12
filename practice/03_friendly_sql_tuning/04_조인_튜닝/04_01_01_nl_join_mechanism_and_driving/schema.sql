-- ---
-- title: schema
-- description: '03_friendly_sql_tuning 책 04_조인_튜닝 장 04_01_01_nl_join_mechanism_and_driving 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE tbl_department (
    dept_id NUMBER PRIMARY KEY,
    dept_name VARCHAR2(30),
    loc VARCHAR2(20)
);

CREATE TABLE tbl_employee (
    emp_id NUMBER PRIMARY KEY,
    emp_name VARCHAR2(30),
    dept_id NUMBER,
    salary NUMBER
);

CREATE INDEX idx_emp_dept ON tbl_employee (dept_id);

INSERT INTO tbl_department VALUES (10, '재무팀', '서울');
INSERT INTO tbl_department VALUES (20, '개발팀', '판교');
INSERT INTO tbl_department VALUES (30, '영업팀', '부산');

INSERT INTO tbl_employee VALUES (101, '이민호', 20, 6000);
INSERT INTO tbl_employee VALUES (102, '박서준', 20, 6500);
INSERT INTO tbl_employee VALUES (103, '송중기', 10, 5000);
COMMIT;
