"""阶段2b 验证：双流发布 + 图片上传 + 筛选（验证表逐行）。

| 步骤           | 输入（虚构）                                | 期望 |
|----------------|---------------------------------------------|------|
| 发布 found     | 双肩包/黑色/图书馆三楼/今天14:00/样张A      | 201，id=1，状态=待认领 |
| 发布 lost      | 描述"黑色双肩包落在自习室"                  | 201，id=2 |
| 列表筛选       | type=found&category=双肩包                  | 只返回 id=1 |
| 图片上传       | 传一张 jpg                                  | 返回可访问 URL，且实际落盘 |
| 未登录发布     | 无 token                                    | 401 |
"""
import os
from datetime import datetime

import pytest

from app.core.config import settings

ITEMS_URL = "/api/v1/items"
SAMPLE_A = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".temp", "sample_a.jpg"))


def _auth_headers(client, username="stu_b"):
    client.post(
        "/api/v1/auth/register",
        json={"username": username, "password": "Passw0rd!", "nickname": "同学乙"},
    )
    r = client.post("/api/v1/auth/login", json={"username": username, "password": "Passw0rd!"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(autouse=True)
def _clean_uploads():
    """测试结束后只清理**本次测试新增**的图片（按快照差集），绝不触碰目录里已有文件。

    历史缺陷：旧实现清空整个 uploads/，跑一次测试套件会误删真实/演示数据
    （2026-12-14 曾误删 11 张演示图片）。快照差集方案保证只删自己创建的产物。
    """
    d = os.path.abspath(settings.UPLOAD_DIR)
    before = set(os.listdir(d)) if os.path.isdir(d) else set()
    yield
    if os.path.isdir(d):
        for f in set(os.listdir(d)) - before:
            try:
                os.remove(os.path.join(d, f))
            except OSError:
                pass


def test_publish_found_then_lost_then_filter(client):
    h = _auth_headers(client)
    today_14 = datetime.now().replace(hour=14, minute=0, second=0, microsecond=0).isoformat()

    # 发布 found：双肩包/黑色/图书馆三楼/今天14:00/样张A
    with open(SAMPLE_A, "rb") as f:
        r1 = client.post(
            ITEMS_URL,
            data={
                "type": "found",
                "category": "双肩包",
                "color": "黑色",
                "location": "图书馆三楼",
                "occurred_at": today_14,
                "description": "在图书馆三楼捡到黑色双肩包（虚构测试数据）",
                "brand": "",
            },
            files={"image": ("sample_a.jpg", f.read(), "image/jpeg")},
            headers=h,
        )
    print("发布 found:", r1.status_code, r1.json())
    assert r1.status_code == 201
    assert r1.json()["id"] == 1
    assert r1.json()["status"] == "待认领"
    assert r1.json()["type"] == "found"

    # 发布 lost：描述"黑色双肩包落在自习室"
    r2 = client.post(
        ITEMS_URL,
        data={
            "type": "lost",
            "category": "双肩包",
            "color": "黑色",
            "location": "自习室",
            "occurred_at": today_14,
            "description": "黑色双肩包落在自习室",
        },
        headers=h,
    )
    print("发布 lost:", r2.status_code, r2.json())
    assert r2.status_code == 201
    assert r2.json()["id"] == 2
    assert r2.json()["type"] == "lost"

    # 列表筛选：type=found&category=双肩包 → 只返回 id=1
    r3 = client.get(ITEMS_URL, params={"type": "found", "category": "双肩包"})
    print("筛选 type=found&category=双肩包:", r3.status_code, [i["id"] for i in r3.json()])
    assert r3.status_code == 200
    ids = [i["id"] for i in r3.json()]
    assert ids == [1]


def test_image_upload_returns_accessible_url_and_saved_on_disk(client):
    h = _auth_headers(client)
    today_14 = datetime.now().replace(hour=14, minute=0, second=0, microsecond=0).isoformat()
    with open(SAMPLE_A, "rb") as f:
        r = client.post(
            ITEMS_URL,
            data={
                "type": "found",
                "category": "水杯",
                "location": "食堂",
                "occurred_at": today_14,
                "description": "食堂捡到水杯（虚构）",
            },
            files={"image": ("sample_a.jpg", f.read(), "image/jpeg")},
            headers=h,
        )
    print("带图发布:", r.status_code, r.json().get("image_path"))
    assert r.status_code == 201
    image_path = r.json()["image_path"]
    assert image_path and image_path.startswith("/uploads/")

    # URL 可访问
    r2 = client.get(image_path)
    print("访问图片 URL:", r2.status_code, r2.headers.get("content-type"), len(r2.content), "bytes")
    assert r2.status_code == 200
    assert (r2.headers.get("content-type") or "").startswith("image")

    # 实际落盘
    disk_path = os.path.join(os.path.abspath(settings.UPLOAD_DIR), os.path.basename(image_path))
    print("落盘文件:", disk_path, os.path.exists(disk_path), os.path.getsize(disk_path), "bytes")
    assert os.path.exists(disk_path)
    assert os.path.getsize(disk_path) > 0


def test_publish_without_token_returns_401(client):
    r = client.post(
        ITEMS_URL,
        data={
            "type": "found",
            "category": "雨伞",
            "location": "教室",
            "occurred_at": "2026-12-10T14:00",
            "description": "未登录尝试发布",
        },
    )
    print("未登录发布:", r.status_code, r.json())
    assert r.status_code == 401


def test_publish_invalid_type_returns_422(client):
    h = _auth_headers(client)
    r = client.post(
        ITEMS_URL,
        data={
            "type": "other",
            "category": "雨伞",
            "location": "教室",
            "occurred_at": "2026-12-10T14:00",
            "description": "非法 type",
        },
        headers=h,
    )
    print("非法 type:", r.status_code, r.json())
    assert r.status_code == 422
