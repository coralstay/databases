-- ---
-- title: schema
-- description: '10_practical_sql 책 15_JSON_데이터_처리 장 15_02_01_jsonb_operators_and_indexing 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: postgres
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE IF NOT EXISTS user_events (
    event_id SERIAL PRIMARY KEY,
    user_id INT,
    payload JSONB
);

TRUNCATE TABLE user_events;
INSERT INTO user_events (user_id, payload) VALUES
(101, '{"action": "login", "device": {"os": "macOS", "browser": "Chrome"}}'),
(102, '{"action": "checkout", "amount": 95000, "items": ["book", "coffee"]}'),
(103, '{"action": "login", "device": {"os": "Linux", "browser": "Firefox"}}');

CREATE INDEX IF NOT EXISTS idx_events_payload ON user_events USING GIN (payload);
