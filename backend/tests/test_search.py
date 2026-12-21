"""阶段3a 验证：关键词搜索。

| 步骤          | 期望 |
|---------------|------|
| q=双肩包      | 返回 lost 那条 |
| q=不存在词    | 空列表 |
"""
from datetime import datetime

ITEMS_URL = "/api/v1/items"
SEARCH_URL = "/api/v1/items/search"


def _publish_lost_backpack(client):
    client.post(
        "/api/v1/auth/register",
        json={"username": "stu_s", "password": "Passw0rd!", "nickname": "同学搜"},
    )
    token = client.post(
        "/api/v1/auth/login", json={"username": "stu_s", "password": "Passw0rd!"}
    ).json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    client.post(
        ITEMS_URL,
        data={
            "type": "lost",
            "category": "双肩包",
            "color": "黑色",
            "location": "自习室",
            "occurred_at": datetime.now().replace(hour=9, minute=0).isoformat(),
            "description": "黑色双肩包落在自习室",
        },
        headers=h,
    )


def test_search_backpack_returns_lost_item(client):
    _publish_lost_backpack(client)
    r = client.get(SEARCH_URL, params={"q": "双肩包"})
    print("搜索 q=双肩包:", r.status_code, [(i["id"], i["type"], i["description"]) for i in r.json()])
    assert r.status_code == 200
    results = r.json()
    assert any(i["type"] == "lost" and "双肩包" in i["description"] for i in results), "应返回 lost 那条"


def test_search_nonexistent_returns_empty(client):
    _publish_lost_backpack(client)
    r = client.get(SEARCH_URL, params={"q": "量子对撞机不存在词"})
    print("搜索 q=不存在词:", r.status_code, r.json())
    assert r.status_code == 200
    assert r.json() == []
