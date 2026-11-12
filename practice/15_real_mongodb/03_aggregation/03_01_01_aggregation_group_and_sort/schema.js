// ---
// title: schema
// description: '15_real_mongodb 책 03_aggregation 장 03_01_01_aggregation_group_and_sort 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
// authors: [coralstay]
// license: AGPL-3.0-only
// status: draft
// created_date: '2026-11-06'
// updated_date: '2026-11-06'
// ---
// @engine: mongo
// [사전 준비 스키마 및 Mock Data]
db.orders.drop();
db.orders.insertMany([
    { _id: 1, cust_id: "abc1", status: "A", amount: 50 },
    { _id: 2, cust_id: "abc1", status: "A", amount: 100 },
    { _id: 3, cust_id: "xyz1", status: "A", amount: 75 },
    { _id: 4, cust_id: "xyz1", status: "D", amount: 25 },
    { _id: 5, cust_id: "abc1", status: "D", amount: 120 }
]);
