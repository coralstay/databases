-- ---
-- title: schema
-- description: '03_friendly_sql_tuning 책 02_인덱스_기본 장 02_03_04_index_skip_scan_mechanism 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE employee_skip (
    emp_id NUMBER PRIMARY KEY,
    gender VARCHAR2(1),
    salary NUMBER
);

CREATE INDEX idx_emp_gender_sal ON employee_skip (gender, salary);

INSERT INTO employee_skip VALUES (1, 'M', 3000);
INSERT INTO employee_skip VALUES (2, 'M', 5000);
INSERT INTO employee_skip VALUES (3, 'M', 8000);
INSERT INTO employee_skip VALUES (4, 'F', 4000);
INSERT INTO employee_skip VALUES (5, 'F', 9000);
COMMIT;
