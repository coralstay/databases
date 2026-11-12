-- ---
-- title: schema
-- description: '03_friendly_sql_tuning 책 01_SQL_처리과정과_IO 장 01_03_01_block_io_and_access_methods 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE perf_benchmark (
    id NUMBER PRIMARY KEY,
    category VARCHAR2(10),
    val NUMBER
);

INSERT INTO perf_benchmark VALUES (1, 'A', 100);
INSERT INTO perf_benchmark VALUES (2, 'B', 200);
INSERT INTO perf_benchmark VALUES (3, 'A', 300);
INSERT INTO perf_benchmark VALUES (4, 'C', 400);
COMMIT;
