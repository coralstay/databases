// ---
// title: test
// description: '15_real_mongodb 책 06_다중컬렉션_조인_lookup 장 06_04_01_aggregation_lookup_left_outer_join 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
// authors: [coralstay]
// license: AGPL-3.0-only
// status: draft
// created_date: '2026-11-06'
// updated_date: '2026-11-06'
// ---
// @engine: mongo
// 검증 테스트 스크립트
const res = db.customers.aggregate([
    { $lookup: { from: "purchases", localField: "_id", foreignField: "cust_id", as: "order_history" } }
]).toArray();
print("Test Passed: " + (res.length === 2 && res[1].order_history.length === 2));
