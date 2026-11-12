-- ---
-- title: schema
-- description: '03_friendly_sql_tuning 책 08_부록_SQL_분석도구 장 08_04_01_dbms_xplan_advanced_options 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE account_audit (
    audit_id NUMBER PRIMARY KEY,
    user_no NUMBER,
    event_type VARCHAR2(20)
);

CREATE INDEX idx_audit_user ON account_audit (user_no);

INSERT INTO account_audit VALUES (1, 1001, 'LOGIN');
INSERT INTO account_audit VALUES (2, 1002, 'LOGOUT');
COMMIT;
