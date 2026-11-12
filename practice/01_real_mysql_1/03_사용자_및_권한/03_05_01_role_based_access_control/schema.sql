-- ---
-- title: schema
-- description: '01_real_mysql_1 책 03_사용자_및_권한 장 03_05_01_role_based_access_control 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: mysql
-- [사전 준비 스키마 및 Mock Data]
CREATE ROLE IF NOT EXISTS r_analyst;
GRANT SELECT ON practice_db.* TO r_analyst;
