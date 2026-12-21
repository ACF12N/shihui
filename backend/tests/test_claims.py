"""阶段3b 验证：认领状态机走全环（六步逐行）。

1. stu_b 对 item1 认领 → pending
2. 答错一问 → rejected，item1 不变（待认领）
3. 再次认领答对三问 → pending_admin
4. admin 确认 → granted；查 item1 → 已认领
5. 对另一条 item 执行 expire → 超期入库
6. 非法流转（granted→pending）→ 409
"""
from datetime import datetime

from app.core.security import hash_password
from app.models import User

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


def _publish(client, headers, type_="found", **kw):
    payload = {
        "type": type_,
        "category": kw.get("category", "双肩包"),
        "color": kw.get("color", "黑色"),
        "location": kw.get("location", "图书馆三楼"),
        "occurred_at": kw.get("occurred_at", datetime.now().replace(hour=14, minute=0).isoformat()),
        "description": kw.get("description", "虚构测试数据"),
    }
    return client.post(ITEMS_URL, data=payload, headers=headers)


def _answer_for(question: str, item: dict) -> str:
    """按问题文本映射正确答案（题库题目关键词 → 物品字段）。"""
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
        return "下午"  # occurred_at 默认 14:00
    return item["description"] or item["category"]


def test_claim_state_machine_full_loop(client, db_session):
    # 场景：stu_a 发布 item1（found 双肩包/黑色/图书馆三楼）
    h_stu_a = _register_login(client, "stu_a")
    r = _publish(client, h_stu_a)
    item1_id = r.json()["id"]
    assert r.status_code == 201

    # 造 admin（注册接口仅开放 student，管理员由种子/内部创建）
    db_session.add(
        User(
            username="admin_t",
            password_hash=hash_password("Passw0rd!"),
            nickname="测试管理员",
            role="admin",
        )
    )
    db_session.commit()
    h_admin = _register_login(client, "admin_t")

    # 1. stu_b 对 item1 认领 → pending
    h_stu_b = _register_login(client, "stu_b")
    r1 = client.post(CLAIMS_URL, json={"item_id": item1_id}, headers=h_stu_b)
    claim1 = r1.json()
    print("步骤1 认领:", r1.status_code, "status =", claim1["status"])
    assert r1.status_code == 201 and claim1["status"] == "pending"
    # 三问快照：3 题、且不泄露 reference
    qa = claim1["qa_snapshot"]
    assert len(qa) == 3
    assert all("reference" not in entry for entry in qa), "快照出参泄露参考答案"
    print("三问快照（脱敏）:", [(e["question"], e.get("answer")) for e in qa])

    # 2. 答错一问（按问题文本映射正确答案，再把第 2 题答错）→ rejected，item1 不变
    item1 = client.get(f"{ITEMS_URL}/{item1_id}").json()
    wrong_answers = ["明显错误答案", "明显错误答案", "明显错误答案"]
    wrong_answers[0] = _answer_for(qa[0]["question"], item1)  # 第 1 题答对
    r2 = client.post(
        f"{CLAIMS_URL}/{claim1['id']}/answer",
        json={"answers": wrong_answers},
        headers=h_stu_b,
    )
    print("步骤2 答错一问:", r2.status_code, "status =", r2.json()["status"])
    assert r2.status_code == 200 and r2.json()["status"] == "rejected"
    item1 = client.get(f"{ITEMS_URL}/{item1_id}").json()
    print("      item1 状态:", item1["status"])
    assert item1["status"] == "待认领", "rejected 后 item 不应变化"

    # 3. 再次认领答对三问 → pending_admin
    r3 = client.post(CLAIMS_URL, json={"item_id": item1_id}, headers=h_stu_b)
    claim2 = r3.json()
    qa2 = claim2["qa_snapshot"]
    item1 = client.get(f"{ITEMS_URL}/{item1_id}").json()
    correct_answers = [_answer_for(e["question"], item1) for e in qa2]
    print("      按题库生成的答案:", list(zip([e["question"] for e in qa2], correct_answers)))
    r3b = client.post(
        f"{CLAIMS_URL}/{claim2['id']}/answer",
        json={"answers": correct_answers},
        headers=h_stu_b,
    )
    print("步骤3 三问全对:", r3b.status_code, "status =", r3b.json()["status"])
    assert r3b.status_code == 200 and r3b.json()["status"] == "pending_admin"
    item1 = client.get(f"{ITEMS_URL}/{item1_id}").json()
    print("      item1 状态:", item1["status"])
    assert item1["status"] == "认领中"

    # 4. admin 确认 → granted；查 item1 → 已认领
    r4 = client.post(f"{CLAIMS_URL}/{claim2['id']}/confirm", headers=h_admin)
    print("步骤4 admin 确认:", r4.status_code, "status =", r4.json()["status"])
    assert r4.status_code == 200 and r4.json()["status"] == "granted"
    item1 = client.get(f"{ITEMS_URL}/{item1_id}").json()
    print("      item1 状态:", item1["status"])
    assert item1["status"] == "已认领"

    # 5. 对另一条 item 执行 expire → 超期入库
    r5i = _publish(client, h_stu_a, category="雨伞", color="蓝色", location="食堂")
    item2_id = r5i.json()["id"]
    r5 = client.post(f"{ITEMS_URL}/{item2_id}/expire", headers=h_admin)
    print("步骤5 超期入库:", r5.status_code, "status =", r5.json()["status"])
    assert r5.status_code == 200 and r5.json()["status"] == "超期入库"
    # 顺带走完整生命周期：超期入库 → 已捐赠
    r5b = client.post(f"{ITEMS_URL}/{item2_id}/donate", headers=h_admin)
    print("      捐赠流转:", r5b.status_code, "status =", r5b.json()["status"])
    assert r5b.status_code == 200 and r5b.json()["status"] == "已捐赠"

    # 6. 非法流转（granted→pending）：对已 granted 的 claim 再提交答案 / 再确认 → 409
    r6a = client.post(
        f"{CLAIMS_URL}/{claim2['id']}/answer",
        json={"answers": ["任意", "任意", "任意"]},
        headers=h_stu_b,
    )
    print("步骤6 非法流转（重复 answer）:", r6a.status_code, r6a.json()["detail"])
    assert r6a.status_code == 409
    r6b = client.post(f"{CLAIMS_URL}/{claim2['id']}/confirm", headers=h_admin)
    print("      非法流转（重复 confirm）:", r6b.status_code, r6b.json()["detail"])
    assert r6b.status_code == 409


def test_cannot_claim_lost_item(client):
    """对 lost（寻物启事）发起认领 → 409：只能对 found 认领。"""
    h = _register_login(client, "stu_x")
    r = _publish(client, h, type_="lost")
    assert r.status_code == 201
    rc = client.post(CLAIMS_URL, json={"item_id": r.json()["id"]}, headers=h)
    print("对 lost 认领:", rc.status_code, rc.json()["detail"])
    assert rc.status_code == 409


def test_student_cannot_confirm(client):
    """学生调用 confirm → 403：角色守卫生效。"""
    h = _register_login(client, "stu_y")
    rc = client.post(f"{CLAIMS_URL}/999/confirm", headers=h)
    print("学生 confirm:", rc.status_code, rc.json()["detail"])
    assert rc.status_code == 403


def test_claim_attempt_limit_and_credit_penalty(client, db_session):
    """频控：同一 (物品, 认领人) 最多 3 次；答错每次扣 5 信用分（下限 0）。"""
    h_a = _register_login(client, "stu_lim_a")
    h_b = _register_login(client, "stu_lim_b")
    item_id = _publish(client, h_a).json()["id"]

    def _credit(username: str) -> int:
        u = db_session.query(User).filter_by(username=username).one()
        db_session.refresh(u)
        return u.credit_score

    assert _credit("stu_lim_b") == 100
    for i in range(3):
        rc = client.post(CLAIMS_URL, json={"item_id": item_id}, headers=h_b)
        assert rc.status_code == 201, f"第 {i + 1} 次认领应能创建"
        claim = rc.json()
        wrong = ["明显错误答案"] * len(claim["qa_snapshot"])
        ra = client.post(
            f"{CLAIMS_URL}/{claim['id']}/answer",
            json={"answers": wrong},
            headers=h_b,
        )
        assert ra.status_code == 200 and ra.json()["status"] == "rejected"
        expected = 100 - 5 * (i + 1)
        assert _credit("stu_lim_b") == expected, f"第 {i + 1} 次答错后信用分应为 {expected}"

    r4 = client.post(CLAIMS_URL, json={"item_id": item_id}, headers=h_b)
    print("第 4 次发起认领:", r4.status_code, r4.json()["detail"])
    assert r4.status_code == 409
    assert "3 次" in r4.json()["detail"]


def test_duplicate_pending_claim_409(client):
    """同一物品已有 pending 认领时重复发起 → 409。"""
    h_a = _register_login(client, "stu_dup_a")
    h_b = _register_login(client, "stu_dup_b")
    item_id = _publish(client, h_a).json()["id"]
    r1 = client.post(CLAIMS_URL, json={"item_id": item_id}, headers=h_b)
    assert r1.status_code == 201
    r2 = client.post(CLAIMS_URL, json={"item_id": item_id}, headers=h_b)
    print("重复 pending 认领:", r2.status_code, r2.json()["detail"])
    assert r2.status_code == 409
    assert "待处理" in r2.json()["detail"]
