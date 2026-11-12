// ---
// title: schema
// description: '15_real_mongodb 책 04_CRUD_배열연산 장 04_02_01_atomic_array_update_operators 절의 실습 환경을 만드는 스키마와 목(Mock) 데이터 준비 스크립트(생성 파일)'
// authors: [coralstay]
// license: AGPL-3.0-only
// status: draft
// created_date: '2026-11-06'
// updated_date: '2026-11-06'
// ---
// @engine: mongo
// [사전 준비 스키마 및 Mock Data]
db.users.drop();
db.users.insertOne({
    _id: 1,
    username: "coder_kim",
    skills: ["SQL", "Python"]
});
