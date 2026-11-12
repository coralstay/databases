// ---
// title: test
// description: '15_real_mongodb 책 04_CRUD_배열연산 장 04_02_01_atomic_array_update_operators 절의 실습 정답을 자동 검증하는 테스트 스크립트(생성 파일)'
// authors: [coralstay]
// license: AGPL-3.0-only
// status: draft
// created_date: '2026-11-06'
// updated_date: '2026-11-06'
// ---
// @engine: mongo
// 검증 테스트 스크립트
const doc = db.users.findOne({ _id: 1 });
print("Test Passed: " + (doc.skills.length === 3 && doc.skills.includes("MongoDB")));
