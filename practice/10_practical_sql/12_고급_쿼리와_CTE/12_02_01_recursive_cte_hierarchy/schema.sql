-- ---
-- title: schema
-- description: '10_practical_sql 책 12_고급_쿼리와_CTE 장 12_02_01_recursive_cte_hierarchy 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
-- authors: [coralstay]
-- license: AGPL-3.0-only
-- status: draft
-- created_date: '2026-11-06'
-- updated_date: '2026-11-06'
-- ---
-- @engine: postgres
-- [사전 준비 스키마 및 Mock Data]
CREATE TABLE IF NOT EXISTS org_chart (
    emp_id INT PRIMARY KEY,
    name VARCHAR(30),
    manager_id INT
);

TRUNCATE TABLE org_chart;
INSERT INTO org_chart VALUES
(1, 'CEO 박대표', NULL),
(2, 'CTO 김이사', 1),
(3, 'CFO 이이사', 1),
(4, '백엔드팀장 최팀장', 2),
(5, '시니어개발자 정수석', 4);
