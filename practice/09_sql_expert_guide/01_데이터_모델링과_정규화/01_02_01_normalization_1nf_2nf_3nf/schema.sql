-- ---
-- title: schema
-- description: '09_sql_expert_guide 책 01_데이터_모델링과_정규화 장 01_02_01_normalization_1nf_2nf_3nf 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
-- [3차 정규화가 완료된 정규형 테이블 구조]
CREATE TABLE student_major (
    major_id VARCHAR2(10) PRIMARY KEY,
    major_name VARCHAR2(30),
    dept_head VARCHAR2(20)
);

CREATE TABLE student_profile (
    student_id NUMBER PRIMARY KEY,
    student_name VARCHAR2(20),
    major_id VARCHAR2(10) REFERENCES student_major(major_id)
);

INSERT INTO student_major VALUES ('CS', '컴퓨터공학과', '이교수');
INSERT INTO student_major VALUES ('EE', '전자공학과', '박교수');

INSERT INTO student_profile VALUES (2026001, '김민수', 'CS');
INSERT INTO student_profile VALUES (2026002, '이지은', 'CS');
INSERT INTO student_profile VALUES (2026003, '박도현', 'EE');
COMMIT;
