"""阶段4.2 验证：语义搜索（关键词优先 → 向量 Top-3 → 降级）。

核心用例：q="书包落自习室"（库里只有"双肩包/图书馆"）→ 仍返回双肩包那条。
"""
from datetime import datetime

ITEMS_URL = "/api/v1/items"
SEARCH_URL = "/api/v1/items/search"


def _register_login(client, username):
    client.post(
        "/api/v1/auth/register",
        json={"username": username, "password": "Passw0rd!", "nickname": username},
    )
    token = client.post(
        "/api/v1/auth/login", json={"username": username, "password": "Passw0rd!"}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _publish_backpack(client, headers):
    now = datetime.now().replace(hour=10, minute=0)
    return client.post(
        ITEMS_URL,
        data={
            "type": "found",
            "category": "双肩包",
            "color": "黑色",
            "location": "图书馆三楼",
            "occurred_at": now.isoformat(),
            "description": "在图书馆三楼捡到一个黑色双肩包（虚构数据）",
        },
        headers=headers,
    )


def test_semantic_search_returns_backpack_for_synonym_query(client):
    """q=书包落自习室：LIKE 不命中（库里没有"书包"字样）→ 语义向量返回双肩包那条。"""
    h = _register_login(client, "stu_sem")
    r = _publish_backpack(client, h)
    assert r.status_code == 201

    r2 = client.get(SEARCH_URL, params={"q": "书包落自习室"})
    print("语义搜索 q=书包落自习室:", r2.status_code, [(i["id"], i["category"], i["location"]) for i in r2.json()])
    assert r2.status_code == 200
    results = r2.json()
    assert results, "语义搜索应返回结果"
    assert results[0]["category"] == "双肩包", "同义词'书包'应命中'双肩包'条目"


def test_keyword_priority_over_semantic(client):
    """关键词命中优先：q=双肩包 直接 LIKE 命中，不走向量。"""
    h = _register_login(client, "stu_kw")
    _publish_backpack(client, h)
    r = client.get(SEARCH_URL, params={"q": "双肩包"})
    print("关键词命中 q=双肩包:", r.status_code, [i["category"] for i in r.json()])
    assert r.status_code == 200
    assert any(i["category"] == "双肩包" for i in r.json())


def test_semantic_degraded_falls_back_to_keyword(client):
    """降级：模型不可用 → 回退纯关键词（命中仍可用，未命中则空）。"""
    from ai.embed import embedder

    h = _register_login(client, "stu_deg")
    _publish_backpack(client, h)

    embedder.force_degrade()  # 模拟模型下载失败
    try:
        r = client.get(SEARCH_URL, params={"q": "双肩包"})
        print("降级后关键词命中 q=双肩包:", r.status_code, len(r.json()), "条")
        assert r.status_code == 200 and len(r.json()) >= 1, "降级后 LIKE 关键词仍可用"

        r2 = client.get(SEARCH_URL, params={"q": "书包落自习室"})
        print("降级后同义词 q=书包落自习室:", r2.status_code, r2.json())
        assert r2.status_code == 200
        assert r2.json() == [], "降级后无语义能力，未命中即空（贴降级说明）"
    finally:
        embedder._load_failed = False  # 恢复，避免影响其他测试
