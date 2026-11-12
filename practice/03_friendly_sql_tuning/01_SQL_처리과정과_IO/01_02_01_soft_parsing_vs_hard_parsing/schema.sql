-- ---
-- title: schema
-- description: '03_friendly_sql_tuning 책 01_SQL_처리과정과_IO 장 01_02_01_soft_parsing_vs_hard_parsing 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE login_history (
    log_id NUMBER PRIMARY KEY,
    user_id VARCHAR2(20),
    ip_addr VARCHAR2(15),
    login_time DATE
);

INSERT INTO login_history VALUES (1, 'user01', '192.168.0.10', SYSDATE);
INSERT INTO login_history VALUES (2, 'user02', '192.168.0.20', SYSDATE);
INSERT INTO login_history VALUES (3, 'user01', '192.168.0.10', SYSDATE);
COMMIT;
