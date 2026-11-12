-- ---
-- title: schema
-- description: '03_friendly_sql_tuning 책 03_인덱스_스캔_효율화 장 03_03_01_index_seek_and_scan 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE emp_tune (
    empno NUMBER(4) PRIMARY KEY,
    ename VARCHAR2(20),
    deptno NUMBER(2),
    sal NUMBER(7,2),
    hiredate DATE
);

CREATE INDEX idx_emp_dept_sal ON emp_tune (deptno, sal);

INSERT INTO emp_tune VALUES (7369, 'SMITH', 20, 800, TO_DATE('1980-12-17', 'YYYY-MM-DD'));
INSERT INTO emp_tune VALUES (7499, 'ALLEN', 30, 1600, TO_DATE('1981-02-20', 'YYYY-MM-DD'));
INSERT INTO emp_tune VALUES (7521, 'WARD', 30, 1250, TO_DATE('1981-02-22', 'YYYY-MM-DD'));
INSERT INTO emp_tune VALUES (7566, 'JONES', 20, 2975, TO_DATE('1981-04-02', 'YYYY-MM-DD'));
INSERT INTO emp_tune VALUES (7654, 'MARTIN', 30, 1250, TO_DATE('1981-09-28', 'YYYY-MM-DD'));
COMMIT;
