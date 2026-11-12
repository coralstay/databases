-- ---
-- title: schema
-- description: '01_real_mysql_1 책 04_아키텍처 장 04_02_03_innodb_mvcc_consistent_read 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE IF NOT EXISTS member_account (
    id INT PRIMARY KEY,
    name VARCHAR(20),
    balance INT
) ENGINE=InnoDB;

TRUNCATE TABLE member_account;
INSERT INTO member_account VALUES (1, 'Alice', 1000);
