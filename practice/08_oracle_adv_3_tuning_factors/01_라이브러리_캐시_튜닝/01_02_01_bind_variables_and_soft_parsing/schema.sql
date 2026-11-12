-- ---
-- title: schema
-- description: '08_oracle_adv_3_tuning_factors 책 01_라이브러리_캐시_튜닝 장 01_02_01_bind_variables_and_soft_parsing 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE member_profiles (
    member_id NUMBER PRIMARY KEY,
    member_email VARCHAR2(50),
    level_code VARCHAR2(2)
);

INSERT INTO member_profiles VALUES (101, 'user1@example.com', 'A');
INSERT INTO member_profiles VALUES (102, 'user2@example.com', 'B');
INSERT INTO member_profiles VALUES (103, 'user3@example.com', 'A');
COMMIT;
