// ---
// title: test
// description: '15_real_mongodb 책 03_aggregation 장 03_01_01_aggregation_group_and_sort 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
// authors: [coralstay]
// license: AGPL-3.0-only
// status: draft
// created_date: '2026-11-06'
// updated_date: '2026-11-06'
// ---
// @engine: mongo
// 검증 테스트 스크립트
const res = db.orders.aggregate([
    { $match: { status: "A" } },
    { $group: { _id: "$cust_id", total: { $sum: "$amount" } } }
]).toArray();
print("Test Passed: " + (res.length === 2));
