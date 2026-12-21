"""消息已读：POST /messages/{id}/read 幂等 + 收件人校验（404）。"""
from app.models import Message, User

MESSAGES_URL = "/api/v1/messages"


def _register_login(client, username):
    client.post(
        "/api/v1/auth/register",
        json={"username": username, "password": "Passw0rd!", "nickname": username},
    )
    token = client.post(
        "/api/v1/auth/login", json={"username": username, "password": "Passw0rd!"}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_mark_read_flow(client, db_session):
    h = _register_login(client, "stu_msg")
    uid = db_session.query(User).filter_by(username="stu_msg").one().id
    db_session.add(Message(recipient_id=uid, type="system", content="测试消息（虚构数据）"))
    db_session.commit()

    msgs = client.get(MESSAGES_URL, headers=h).json()
    assert msgs and msgs[0]["is_read"] is False

    r = client.post(f"{MESSAGES_URL}/{msgs[0]['id']}/read", headers=h)
    print("标记已读:", r.status_code, r.json()["is_read"])
    assert r.status_code == 200 and r.json()["is_read"] is True

    r2 = client.post(f"{MESSAGES_URL}/{msgs[0]['id']}/read", headers=h)
    assert r2.status_code == 200, "幂等：重复标记仍 200"

    after = client.get(MESSAGES_URL, headers=h).json()
    assert after[0]["is_read"] is True

    h_other = _register_login(client, "stu_msg_other")
    r3 = client.post(f"{MESSAGES_URL}/{msgs[0]['id']}/read", headers=h_other)
    print("他人消息标记:", r3.status_code, r3.json()["detail"])
    assert r3.status_code == 404
