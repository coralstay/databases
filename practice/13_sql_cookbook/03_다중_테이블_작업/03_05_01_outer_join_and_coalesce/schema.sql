-- ---
-- title: schema
-- description: '13_sql_cookbook 책 03_다중_테이블_작업 장 03_05_01_outer_join_and_coalesce 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: multi
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE dept (
    deptno INT PRIMARY KEY,
    dname VARCHAR(14),
    loc VARCHAR(13)
);

CREATE TABLE emp (
    empno INT PRIMARY KEY,
    ename VARCHAR(10),
    deptno INT
);

INSERT INTO dept VALUES (10, 'ACCOUNTING', 'NEW YORK');
INSERT INTO dept VALUES (20, 'RESEARCH', 'DALLAS');
INSERT INTO dept VALUES (30, 'SALES', 'CHICAGO');
INSERT INTO dept VALUES (40, 'OPERATIONS', 'BOSTON');

INSERT INTO emp VALUES (7369, 'SMITH', 20);
INSERT INTO emp VALUES (7499, 'ALLEN', 30);
INSERT INTO emp VALUES (7521, 'WARD', 30);
