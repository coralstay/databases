-- ---
-- title: schema
-- description: '09_sql_expert_guide 책 02_계층형_질의 장 02_05_01_start_with_connect_by_prior 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE emp_hierarchy (
    empno NUMBER PRIMARY KEY,
    ename VARCHAR2(20),
    job VARCHAR2(20),
    mgr NUMBER
);

INSERT INTO emp_hierarchy VALUES (7839, 'KING', 'PRESIDENT', NULL);
INSERT INTO emp_hierarchy VALUES (7566, 'JONES', 'MANAGER', 7839);
INSERT INTO emp_hierarchy VALUES (7698, 'BLAKE', 'MANAGER', 7839);
INSERT INTO emp_hierarchy VALUES (7782, 'CLARK', 'MANAGER', 7839);
INSERT INTO emp_hierarchy VALUES (7788, 'SCOTT', 'ANALYST', 7566);
INSERT INTO emp_hierarchy VALUES (7902, 'FORD', 'ANALYST', 7566);
INSERT INTO emp_hierarchy VALUES (7369, 'SMITH', 'CLERK', 7902);
COMMIT;
