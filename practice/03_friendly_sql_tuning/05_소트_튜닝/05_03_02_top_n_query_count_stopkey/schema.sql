-- ---
-- title: schema
-- description: '03_friendly_sql_tuning 책 05_소트_튜닝 장 05_03_02_top_n_query_count_stopkey 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: oracle
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE notice_article (
    art_id NUMBER PRIMARY KEY,
    category_id NUMBER,
    reg_date DATE,
    title VARCHAR2(100)
);

CREATE INDEX idx_notice_cat_date ON notice_article (category_id, reg_date DESC);

INSERT INTO notice_article VALUES (1, 10, TO_DATE('2026-10-01', 'YYYY-MM-DD'), '공지 1');
INSERT INTO notice_article VALUES (2, 10, TO_DATE('2026-10-05', 'YYYY-MM-DD'), '공지 2');
INSERT INTO notice_article VALUES (3, 10, TO_DATE('2026-10-15', 'YYYY-MM-DD'), '공지 3');
INSERT INTO notice_article VALUES (4, 10, TO_DATE('2026-10-20', 'YYYY-MM-DD'), '공지 4');
COMMIT;
