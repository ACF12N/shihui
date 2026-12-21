"""匹配推送服务（阶段4.3）。

- 发布新物品后触发：新 item 与对侧流（lost↔found）逐对打分
- score ≥ 0.75 → 写 matches 表 + 向失主/拾者双向推送 messages
- 语义模型不可用 → embedding 维度记 0 分（其余维度照算，不阻塞主流程）
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy.orm import Session  # noqa: E402

from ..models import Item, Match, Message  # noqa: E402


def _embedding_cosine(text_a: str, text_b: str) -> float:
    """两条描述文本的余弦相似度；模型不可用/异常 → 0.0。"""
    try:
        from ai.embed.embedder import embed

        import numpy as np

        vecs = embed([text_a, text_b])
        if vecs is None:
            return 0.0
        return float(np.dot(vecs[0], vecs[1]))
    except Exception:
        return 0.0


def compute_score(db: Session, lost: Item, found: Item) -> dict:
    """对一对 lost/found 计算五维分数。"""
    from ai.match.scoring import (
        dim_category,
        dim_color_brand,
        dim_detail,
        dim_spatiotemporal,
        score_match,
    )

    cat = dim_category(lost.category, found.category)
    emb = _embedding_cosine(
        " ".join(filter(None, [lost.category, lost.color, lost.brand, lost.description])),
        " ".join(filter(None, [found.category, found.color, found.brand, found.description])),
    )
    cb = dim_color_brand(lost.color, found.color, lost.brand, found.brand)
    st = dim_spatiotemporal(lost.occurred_at, found.occurred_at, lost.location, found.location)
    dt = dim_detail(lost.description, found.description)
    total = score_match(cat, emb, cb, st, dt)
    return {
        "category": round(cat, 4),
        "embedding": round(emb, 4),
        "color_brand": round(cb, 4),
        "spatiotemporal": round(st, 4),
        "detail": round(dt, 4),
        "score": round(total, 4),
    }


def match_and_push(db: Session, new_item: Item) -> list[dict]:
    """以新发布的 item 为锚，与对侧流全部待认领物品配对打分。

    - >= 0.75 → matches 落库 + 双向 messages 推送
    - 返回本次全部匹配对（含分数），供日志/调试
    """
    from ai.match.scoring import ALGO_VERSION, PUSH_THRESHOLD, should_push

    if new_item.type == "lost":
        lost_item, found_item = new_item, None
        counterparts = (
            db.query(Item)
            .filter(Item.type == "found", Item.status == "待认领", Item.id != new_item.id)
            .all()
        )
        pairs = [(new_item, c) for c in counterparts]
    elif new_item.type == "found":
        counterparts = (
            db.query(Item)
            .filter(Item.type == "lost", Item.status == "待认领", Item.id != new_item.id)
            .all()
        )
        pairs = [(c, new_item) for c in counterparts]
    else:
        return []

    results = []
    for lost, found in pairs:
        dims = compute_score(db, lost, found)
        score = dims["score"]
        pushed = False
        if should_push(score):
            exists = (
                db.query(Match)
                .filter(
                    Match.item_id_lost == lost.id,
                    Match.item_id_found == found.id,
                )
                .first()
            )
            if not exists:
                db.add(
                    Match(
                        item_id_lost=lost.id,
                        item_id_found=found.id,
                        score=score,
                        algo_version=ALGO_VERSION,
                        pushed=True,
                    )
                )
                content = (
                    f"发现高相似匹配（得分 {score}）："
                    f"您发布的「{lost.category}」（#{lost.id}）"
                    f"与「{found.category}」（#{found.id}）疑似同一件物品，请前往查看。"
                )
                db.add(Message(recipient_id=lost.user_id, type="push", content=content))
                db.add(Message(recipient_id=found.user_id, type="push", content=content))
                pushed = True
        results.append(
            {
                "item_id_lost": lost.id,
                "item_id_found": found.id,
                **dims,
                "push_threshold": PUSH_THRESHOLD,
                "pushed": pushed,
            }
        )
    db.commit()
    return results
