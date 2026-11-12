-- ---
-- title: schema
-- description: '02_real_mysql_2 책 13_스토어드_프로그램 장 13_02_01_stored_procedure_and_transaction 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE IF NOT EXISTS wallet (
    user_id INT PRIMARY KEY,
    balance INT
) ENGINE=InnoDB;

TRUNCATE TABLE wallet;
INSERT INTO wallet VALUES (1, 5000);
