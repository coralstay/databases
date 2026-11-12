// ---
// title: schema
// description: '15_real_mongodb 책 06_다중컬렉션_조인_lookup 장 06_04_01_aggregation_lookup_left_outer_join 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
// authors: [coralstay]
// license: AGPL-3.0-only
// status: draft
// created_date: '2026-11-06'
// updated_date: '2026-11-06'
// ---
// @engine: mongo
// [사전 준비 스키마 및 Mock Data]
db.customers.drop();
db.purchases.drop();

db.customers.insertMany([
    { _id: 1, name: "박지성" },
    { _id: 2, name: "손흥민" }
]);

db.purchases.insertMany([
    { _id: 101, cust_id: 2, item: "축구화", price: 250000 },
    { _id: 102, cust_id: 2, item: "유니폼", price: 120000 }
]);
