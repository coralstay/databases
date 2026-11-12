-- ---
-- title: schema
-- description: '01_real_mysql_1 책 07_데이터_암호화 장 07_03_01_tde_table_encryption 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE IF NOT EXISTS secure_card_info (
    card_id INT PRIMARY KEY,
    card_hash VARCHAR(64) NOT NULL
) ENGINE=InnoDB;

INSERT INTO secure_card_info VALUES (1, '9f83cf7b8...hash');
