"""阶段4.1 集成验证：POST /api/v1/items/detect 全链路（HTTP）。"""
import os

ITEMS_URL = "/api/v1/items"
BACKPACK_SAMPLE = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", ".temp", "samples", "backpack_person.png")
)


def _register_login(client, username):
    client.post(
        "/api/v1/auth/register",
        json={"username": username, "password": "Passw0rd!", "nickname": username},
    )
    token = client.post(
        "/api/v1/auth/login", json={"username": username, "password": "Passw0rd!"}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_detect_endpoint_returns_category(client):
    h = _register_login(client, "stu_detect")
    with open(BACKPACK_SAMPLE, "rb") as f:
        r = client.post(
            f"{ITEMS_URL}/detect",
            files={"image": ("backpack.png", f.read(), "image/png")},
            headers=h,
        )
    print("POST /items/detect:", r.status_code, r.json())
    assert r.status_code == 200
    body = r.json()
    assert body is not None, "识别失败时应返回 null（前端回退手动填表）"
    assert body["category"] == "双肩包"
    assert body["conf"] > 0.5
