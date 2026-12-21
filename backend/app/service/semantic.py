"""语义搜索服务（阶段4.2）：

调度策略（任务书规定）：
1. 关键词命中优先（LIKE 级）
2. 未命中 → sentence-transformers 向量 Top-3
3. 模型不可用（下载失败/依赖缺失）→ 降级纯关键词（本层返回空，由端点回退）
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]  # backend/app/service → shihui
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy.orm import Session  # noqa: E402

from ..crud.item import list_items  # noqa: E402
from ..models import Item  # noqa: E402

# 语义相关性下限：低于该分数的候选视为无关（保证"不存在词 → 空"）
MIN_SIM_THRESHOLD = 0.30


def smart_search(db: Session, q: str, top_k: int = 3):
    """返回 (items, mode, scores)：

    - mode="keyword"：关键词命中，scores 为 None
    - mode="semantic"：向量 Top-K，scores=[(item_id, 相似度)]
    - mode="degraded"：模型不可用，降级纯关键词（结果可能为空）
    """
    keyword_hits = list_items(db, q=q)
    if keyword_hits:
        return keyword_hits, "keyword", None

    items = (
        db.query(Item)
        .order_by(Item.created_at.desc(), Item.id.desc())
        .limit(200)
        .all()
    )
    if not items:
        return [], "keyword", None

    try:
        from ai.embed.embedder import semantic_rank
    except Exception:
        return [], "degraded", None

    docs = [
        " ".join(filter(None, [i.category, i.color, i.brand, i.description, i.location]))
        for i in items
    ]
    ranked = semantic_rank(q, docs, top_k=top_k)
    if ranked is None:
        # 降级：纯关键词（此分支关键词已无命中 → 空结果）
        return [], "degraded", None

    # 相关性阈值过滤：低于 MIN_SIM_THRESHOLD 视为无关（保证"不存在词 → 空"）
    ranked = [(idx, score) for idx, score in ranked if score >= MIN_SIM_THRESHOLD]

    scores = [(items[idx].id, round(score, 4)) for idx, score in ranked]
    return [items[idx] for idx, _ in ranked], "semantic", scores
