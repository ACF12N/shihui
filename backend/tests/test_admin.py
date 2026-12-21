"""阶段3c 验证：管理端统计。

| 步骤           | 期望 |
|----------------|------|
| admin 访问     | 200，含统计 JSON（总数/找回率/按类别统计） |
| 学生访问       | 403  |
"""
from datetime import datetime

from app.core.security import hash_password
from app.models import User

STATS_URL = "/api/v1/admin/stats"
ITEMS_URL = "/api/v1/items"
CLAIMS_URL = "/api/v1/claims"


def _register_login(client, username, password="Passw0rd!"):
    client.post(
        "/api/v1/auth/register",
        json={"username": username, "password": password, "nickname": username},
    )
    token = client.post(
        "/api/v1/auth/login", json={"username": username, "password": password}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _answer_for(question: str, item: dict) -> str:
    """按问题文本映射正确答案（与 ai/qa 题库关键词对齐）。"""
    q = question
    if "颜色" in q:
        return item["color"]
    if "品牌" in q or "型号" in q:
        return item["brand"] or item["category"]
    if "类别" in q or "类型" in q:
        return item["category"]
    if "哪里" in q or "地点" in q:
        return item["location"]
    if "时段" in q:
        return "下午"
    return item["description"] or item["category"]


def _seed_scene(client, db_session):
    """造数据：3 found（1 已认领）+ 1 lost。"""
    h = _register_login(client, "stu_stat")
    now = datetime.now().replace(hour=14, minute=0)
    # found 双肩包（将被认领闭环到已认领）
    r1 = client.post(ITEMS_URL, data={
        "type": "found", "category": "双肩包", "color": "黑色",
        "location": "图书馆三楼", "occurred_at": now.isoformat(),
        "description": "虚构：黑色双肩包",
    }, headers=h)
    # found 雨伞
    client.post(ITEMS_URL, data={
        "type": "found", "category": "雨伞", "color": "蓝色",
        "location": "食堂", "occurred_at": now.isoformat(),
        "description": "虚构：蓝色雨伞",
    }, headers=h)
    # found 水杯
    client.post(ITEMS_URL, data={
        "type": "found", "category": "水杯", "color": "白色",
        "location": "教室", "occurred_at": now.isoformat(),
        "description": "虚构：白色水杯",
    }, headers=h)
    # lost 耳机
    client.post(ITEMS_URL, data={
        "type": "lost", "category": "耳机", "color": "黑色",
        "location": "宿舍", "occurred_at": now.isoformat(),
        "description": "虚构：黑色耳机",
    }, headers=h)

    # 把第一条 found 走认领闭环到已认领
    item_id = r1.json()["id"]
    rc = client.post(CLAIMS_URL, json={"item_id": item_id}, headers=h)
    cid = rc.json()["id"]
    # 参考答案从 item 本身来：按问题文本动态映射（题序由 ai/qa 题库决定）
    item = client.get(f"{ITEMS_URL}/{item_id}").json()
    answers = [_answer_for(e["question"], item) for e in rc.json()["qa_snapshot"]]
    client.post(f"{CLAIMS_URL}/{cid}/answer", json={"answers": answers}, headers=h)
    # admin 确认
    db_session.add(User(username="admin_stat", password_hash=hash_password("Passw0rd!"),
                        nickname="统计管理员", role="admin"))
    db_session.commit()
    h_admin = _register_login(client, "admin_stat")
    client.post(f"{CLAIMS_URL}/{cid}/confirm", headers=h_admin)
    return h_admin


def test_admin_stats_returns_200(client, db_session):
    h_admin = _seed_scene(client, db_session)
    r = client.get(STATS_URL, headers=h_admin)
    print("admin 访问 /admin/stats:", r.status_code, r.json())
    assert r.status_code == 200
    body = r.json()
    assert body["total_items"] == 4
    assert body["found_count"] == 3
    assert body["lost_count"] == 1
    assert body["claimed_count"] == 1
    assert abs(body["recovery_rate"] - round(1 / 3, 4)) < 1e-6, "找回率 = 已认领/found 总数"
    cats = {c["category"]: c["count"] for c in body["category_stats"]}
    assert cats["双肩包"] == 1 and cats["雨伞"] == 1 and cats["耳机"] == 1


def test_student_stats_returns_403(client):
    h = _register_login(client, "stu_no_admin")
    r = client.get(STATS_URL, headers=h)
    print("学生访问 /admin/stats:", r.status_code, r.json())
    assert r.status_code == 403


def test_anonymous_stats_returns_401(client):
    r = client.get(STATS_URL)
    print("未登录访问 /admin/stats:", r.status_code, r.json())
    assert r.status_code == 401
