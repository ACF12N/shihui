"""阶段4.3 验证：五维匹配打分（公式照抄任务书）+ 推送集成。

单测两组固定输入（pytest 断言精确到小数点后 3 位）：
- 正例：1, 0.9, 1, 0.8, 0.6 → score = 0.905 → 推送
- 反例：0, 0.3, 0, 0.2, 0 → score = 0.105 → 不推送
"""
import os
import sys
from datetime import datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)

from ai.match.scoring import PUSH_THRESHOLD, score_match, should_push  # noqa: E402

ITEMS_URL = "/api/v1/items"
MATCHES_URL = "/api/v1/matches"
MESSAGES_URL = "/api/v1/messages"


def test_positive_case_push():
    s = score_match(1, 0.9, 1, 0.8, 0.6)
    print(f"正例 score = {round(s, 3)}（阈值 {PUSH_THRESHOLD}）")
    assert round(s, 3) == 0.905
    assert should_push(s) is True


def test_negative_case_no_push():
    s = score_match(0, 0.3, 0, 0.2, 0)
    print(f"反例 score = {round(s, 3)}（阈值 {PUSH_THRESHOLD}）")
    assert round(s, 3) == 0.105
    assert should_push(s) is False


def _register_login(client, username):
    client.post(
        "/api/v1/auth/register",
        json={"username": username, "password": "Passw0rd!", "nickname": username},
    )
    token = client.post(
        "/api/v1/auth/login", json={"username": username, "password": "Passw0rd!"}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_publish_similar_pair_triggers_bidirectional_push(client, db_session):
    """高相似 lost/found 发布后：matches 落库 + 双方各收到 push 消息。"""
    h_finder = _register_login(client, "stu_finder")
    r_found = client.post(
        ITEMS_URL,
        data={
            "type": "found",
            "category": "双肩包",
            "color": "黑色",
            "location": "图书馆三楼",
            "occurred_at": datetime.now().replace(hour=14, minute=0).isoformat(),
            "description": "在图书馆三楼捡到黑色双肩包，包上有一个小狗挂饰（虚构数据）",
        },
        headers=h_finder,
    )
    assert r_found.status_code == 201
    print("发布 found:", r_found.json()["id"], "（随后匹配器会与 lost 流配对）")

    h_owner = _register_login(client, "stu_owner")
    r_lost = client.post(
        ITEMS_URL,
        data={
            "type": "lost",
            "category": "双肩包",
            "color": "黑色",
            "location": "图书馆三楼",
            "occurred_at": datetime.now().replace(hour=15, minute=0).isoformat(),
            "description": "黑色双肩包落在图书馆三楼，包上有一个小狗挂饰（虚构数据）",
        },
        headers=h_owner,
    )
    assert r_lost.status_code == 201
    print("发布 lost:", r_lost.json()["id"], "（发布即触发五维匹配）")

    # 失主查看匹配
    r_m = client.get(MATCHES_URL, headers=h_owner)
    print("失主 /matches:", r_m.status_code, [(m["item_id_lost"], m["item_id_found"], float(m["score"])) for m in r_m.json()])
    assert r_m.status_code == 200
    matches = r_m.json()
    assert matches, "高相似对应产生匹配记录"
    assert float(matches[0]["score"]) >= PUSH_THRESHOLD

    # 双向消息
    r_msg_owner = client.get(MESSAGES_URL, headers=h_owner)
    r_msg_finder = client.get(MESSAGES_URL, headers=h_finder)
    print("失主 /messages:", r_msg_owner.status_code, [m["content"] for m in r_msg_owner.json()])
    print("拾者 /messages:", r_msg_finder.status_code, [m["content"] for m in r_msg_finder.json()])
    assert any(m["type"] == "push" for m in r_msg_owner.json()), "失主应收到推送"
    assert any(m["type"] == "push" for m in r_msg_finder.json()), "拾者应收到推送（双向）"


def test_color_brand_normalization():
    """输入归一：黑==黑色、Nike==nike（公式与权重不变，仅输入卫生）。"""
    from ai.match.scoring import dim_color_brand

    # 颜色同义命中 + 品牌缺失中性 0.5 → 0.6×1 + 0.4×0.5 = 0.8
    assert abs(dim_color_brand("黑", "黑色", "", "") - 0.8) < 1e-9
    # 空白/大小写归一后全命中 → 1.0
    assert abs(dim_color_brand(" 黑色 ", "黑", "Nike", "nike") - 1.0) < 1e-9
    # 都不同 → 0.0
    assert dim_color_brand("黑", "白色", "Nike", "adidas") == 0.0
    print("归一化:", dim_color_brand("黑", "黑色", "", ""), dim_color_brand("黑色", "黑", "Nike", "nike"))
