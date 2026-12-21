"""阶段2a 验证：JWT 三角色登录（验证表逐行）。

| 步骤             | 期望 |
|------------------|------|
| 注册 stu_b       | 201，返回 id |
| 注册重复         | 409  |
| 登录 正确密码    | 200，含 access_token |
| 登录 密码错      | 401  |
| 无 token /auth/me| 401  |
"""
from app.models import User

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
ME_URL = "/api/v1/auth/me"

STU_B = {"username": "stu_b", "password": "Passw0rd!", "nickname": "同学乙"}


def test_register_returns_201_with_id(client):
    r = client.post(REGISTER_URL, json=STU_B)
    print("注册:", r.status_code, r.json())
    assert r.status_code == 201
    body = r.json()
    assert "id" in body
    assert body["username"] == "stu_b"
    assert body["role"] == "student"
    assert body["credit_score"] == 100


def test_register_duplicate_returns_409(client):
    r1 = client.post(REGISTER_URL, json=STU_B)
    assert r1.status_code == 201
    r2 = client.post(REGISTER_URL, json=STU_B)
    print("重复注册:", r2.status_code, r2.json())
    assert r2.status_code == 409
    assert "已存在" in r2.json()["detail"]


def test_login_correct_returns_200_with_token(client):
    client.post(REGISTER_URL, json=STU_B)
    r = client.post(LOGIN_URL, json={"username": "stu_b", "password": "Passw0rd!"})
    print("登录成功:", r.status_code, {**r.json(), "access_token": r.json()["access_token"][:20] + "..."})
    assert r.status_code == 200
    assert r.json().get("access_token")
    assert r.json()["role"] == "student"


def test_login_wrong_password_returns_401(client):
    client.post(REGISTER_URL, json=STU_B)
    r = client.post(LOGIN_URL, json={"username": "stu_b", "password": "WrongPass1!"})
    print("密码错误:", r.status_code, r.json())
    assert r.status_code == 401


def test_me_without_token_returns_401(client):
    r = client.get(ME_URL)
    print("无 token 访问 /auth/me:", r.status_code, r.json())
    assert r.status_code == 401


def test_me_with_token_returns_200(client):
    client.post(REGISTER_URL, json=STU_B)
    token = client.post(
        LOGIN_URL, json={"username": "stu_b", "password": "Passw0rd!"}
    ).json()["access_token"]
    r = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
    print("带 token 访问 /auth/me:", r.status_code, r.json())
    assert r.status_code == 200
    assert r.json()["username"] == "stu_b"


def test_register_password_hashed_not_plaintext(client, db_session):
    """合规：库里存的是 bcrypt 哈希，不是明文密码。"""
    client.post(REGISTER_URL, json=STU_B)
    u = db_session.query(User).filter(User.username == "stu_b").first()
    print("password_hash 前 10 位:", u.password_hash[:10])
    assert u.password_hash != "Passw0rd!"
    assert u.password_hash.startswith("$2b$")
