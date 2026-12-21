"""阶段3d 验证：admin 删除物品权限（含级联清理）。

| 步骤                     | 期望 |
|--------------------------|------|
| admin 删除物品           | 200；item / 关联 claims / 关联 matches 全部清理 |
| 学生访问管理列表         | 403  |
| 学生调用删除             | 403  |
| 删除不存在的物品         | 404  |
"""
from datetime import datetime

from app.core.security import hash_password
from app.models import Claim, Item, Match, User

ITEMS_URL = "/api/v1/items"
ADMIN_ITEMS_URL = "/api/v1/admin/items"


def _register_login(client, username, password="Passw0rd!"):
    client.post(
        "/api/v1/auth/register",
        json={"username": username, "password": password, "nickname": username},
    )
    token = client.post(
        "/api/v1/auth/login", json={"username": username, "password": password}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _admin_login(client, db_session, username, password="Passw0rd!"):
    """注册接口只造学生；admin 角色需直插库（与 test_admin.py 同模式）。"""
    db_session.add(User(
        username=username, password_hash=hash_password(password),
        nickname=username, role="admin", student_no_hash=username,
    ))
    db_session.commit()
    token = client.post(
        "/api/v1/auth/login", json={"username": username, "password": password}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _publish(client, headers, item_type, **overrides):
    payload = {
        "type": item_type,
        "category": "双肩包",
        "color": "黑色",
        "location": "图书馆三楼",
        "occurred_at": datetime.now().isoformat(),
        "description": "虚构：黑色双肩包，侧袋有小狗挂饰",
    }
    payload.update(overrides)
    r = client.post(ITEMS_URL, data=payload, headers=headers)
    assert r.status_code == 201
    return r.json()["id"]


def test_admin_delete_item_success_and_cascade(client, db_session):
    h_stu = _register_login(client, "stu_del")
    h_admin = _admin_login(client, db_session, "admin_del")

    # 造关联：镜像对自动产生 match；对 found 发起认领产生 claim
    lost_id = _publish(client, h_stu, "lost")
    found_id = _publish(client, h_stu, "found")
    client.post("/api/v1/claims", json={"item_id": found_id}, headers=h_stu)

    assert db_session.query(Match).filter(
        (Match.item_id_lost == lost_id) & (Match.item_id_found == found_id)
    ).count() == 1, "镜像发布应自动产生一条匹配"
    assert db_session.query(Claim).filter(Claim.item_id == found_id).count() == 1

    # admin 删除 found 物品
    r = client.delete(f"{ADMIN_ITEMS_URL}/{found_id}", headers=h_admin)
    print("admin 删除物品:", r.status_code, r.json())
    assert r.status_code == 200
    assert r.json() == {"deleted": found_id}

    # 级联验证：item、claims、matches 全部清理
    assert db_session.get(Item, found_id) is None
    assert db_session.query(Claim).filter(Claim.item_id == found_id).count() == 0
    assert db_session.query(Match).filter(
        (Match.item_id_lost == lost_id) & (Match.item_id_found == found_id)
    ).count() == 0
    # 另一侧物品保留
    assert db_session.get(Item, lost_id) is not None


def test_admin_items_list_requires_admin(client):
    h_stu = _register_login(client, "stu_del2")
    r = client.get(ADMIN_ITEMS_URL, headers=h_stu)
    print("学生访问物品管理列表:", r.status_code)
    assert r.status_code == 403


def test_student_delete_returns_403(client):
    h_stu = _register_login(client, "stu_del3")
    _publish(client, h_stu, "found")
    r = client.delete(f"{ADMIN_ITEMS_URL}/1", headers=h_stu)
    print("学生调用删除:", r.status_code)
    assert r.status_code == 403


def test_admin_delete_missing_returns_404(client, db_session):
    h_admin = _admin_login(client, db_session, "admin_del4")
    r = client.delete(f"{ADMIN_ITEMS_URL}/99999", headers=h_admin)
    print("删除不存在的物品:", r.status_code)
    assert r.status_code == 404
