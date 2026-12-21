"""阶段1 验证 v1-1：建表成功、五张表可插入、外键级联（删 item 时其 claims 跟随）。"""
from datetime import datetime

from sqlalchemy import inspect, text

from app.models import User, Item, Claim, Match, Message


def _make_user(db, username="stu_t"):
    u = User(
        username=username,
        password_hash="$2b$12$fakehashfakehashfakehashfakehashfakehash",
        student_no_hash="a" * 64,
        nickname="同学测",
        role="student",
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _make_item(db, user_id, type_="found", status="待认领"):
    it = Item(
        user_id=user_id,
        type=type_,
        category="双肩包",
        brand="虚构品牌",
        color="黑色",
        description="虚构测试数据：黑色双肩包",
        image_path=None,
        location="图书馆三楼",
        occurred_at=datetime(2026, 12, 10, 14, 0, 0),
        status=status,
    )
    db.add(it)
    db.commit()
    db.refresh(it)
    return it


def test_tables_created(db_engine):
    """建表成功：五张表全部存在且列结构符合 0.5 数据模型。"""
    insp = inspect(db_engine)
    tables = set(insp.get_table_names())
    expected = {"users", "items", "claims", "matches", "messages"}
    assert expected <= tables, f"缺表: {expected - tables}"

    # 关键字段抽查（验收基准 0.5）
    user_cols = {c["name"] for c in insp.get_columns("users")}
    assert {"id", "username", "nickname", "role", "credit_score"} <= user_cols
    item_cols = {c["name"] for c in insp.get_columns("items")}
    assert {"id", "user_id", "type", "category", "color", "location", "status"} <= item_cols
    claim_cols = {c["name"] for c in insp.get_columns("claims")}
    assert {"id", "item_id", "claimant_id", "qa_snapshot", "status"} <= claim_cols
    match_cols = {c["name"] for c in insp.get_columns("matches")}
    assert {"id", "item_id_lost", "item_id_found", "score", "algo_version", "pushed"} <= match_cols
    msg_cols = {c["name"] for c in insp.get_columns("messages")}
    assert {"id", "recipient_id", "type", "content", "is_read"} <= msg_cols


def test_insert_all_five_tables(db_session):
    """五张表均可插入并读回。"""
    u = _make_user(db_session, "stu_ins")
    it = _make_item(db_session, u.id)

    c = Claim(
        item_id=it.id,
        claimant_id=u.id,
        qa_snapshot=[{"question": "包里有什么?", "reference": "x", "answer": "x", "correct": True}],
        proof_image=None,
        status="pending",
    )
    db_session.add(c)

    it2 = Item(
        user_id=u.id, type="lost", category="双肩包", color="黑色",
        description="虚构：黑色双肩包落在自习室", location="自习室",
        occurred_at=datetime(2026, 12, 10, 9, 0, 0), status="待认领",
    )
    db_session.add(it2)
    db_session.commit()
    m = Match(item_id_lost=it2.id, item_id_found=it.id, score=0.905, algo_version="v1", pushed=False)
    msg = Message(recipient_id=u.id, type="push", content="发现疑似匹配", is_read=False)
    db_session.add_all([m, msg])
    db_session.commit()

    assert db_session.query(User).count() == 1
    assert db_session.query(Item).count() == 2
    assert db_session.query(Claim).count() == 1
    assert db_session.query(Match).count() == 1
    assert db_session.query(Message).count() == 1

    m2 = db_session.query(Match).first()
    assert float(m2.score) == 0.905
    assert m2.algo_version == "v1"
    c2 = db_session.query(Claim).first()
    assert c2.qa_snapshot[0]["question"] == "包里有什么?"
    assert c2.status == "pending"
    it_back = db_session.query(Item).filter(Item.id == it.id).first()
    assert it_back.status == "待认领"


def test_cascade_delete_item_claims_follow(db_session):
    """外键级联：直接在数据库层 DELETE items，其 claims 必须跟随消失。"""
    u = _make_user(db_session, "stu_casc")
    it = _make_item(db_session, u.id)
    item_id = it.id
    user_id = u.id
    c = Claim(item_id=item_id, claimant_id=user_id, qa_snapshot=[], status="pending")
    db_session.add(c)
    db_session.commit()
    assert db_session.query(Claim).count() == 1

    # 不走 ORM 关系级联，直接执行 SQL 删除，验证数据库外键 ON DELETE CASCADE
    db_session.execute(text("DELETE FROM items WHERE id = :iid"), {"iid": item_id})
    db_session.commit()

    assert db_session.query(Item).filter(Item.id == item_id).first() is None
    assert db_session.query(Claim).count() == 0, "删 item 后其 claims 未跟随删除，外键级联失效"
