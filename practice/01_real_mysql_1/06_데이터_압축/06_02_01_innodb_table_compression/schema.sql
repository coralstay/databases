-- ---
-- title: schema
-- description: '01_real_mysql_1 책 06_데이터_압축 장 06_02_01_innodb_table_compression 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE IF NOT EXISTS compressed_log (
    log_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    log_data TEXT,
    created_at DATETIME
) ENGINE=InnoDB ROW_FORMAT=COMPRESSED KEY_BLOCK_SIZE=8;

INSERT INTO compressed_log (log_data, created_at) VALUES 
('MySQL 8.0 InnoDB Compressed Table Test Payload Data...', NOW());
