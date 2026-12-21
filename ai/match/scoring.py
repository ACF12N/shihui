"""五维匹配打分（阶段4.3）。

公式（任务书规定，不许改）：
    score = 0.35×类别一致 + 0.25×embedding余弦 + 0.15×颜色/品牌匹配
          + 0.15×时空邻近(时间衰减) + 0.10×描述细节命中
    score ≥ 0.75 → 双向推送（matches 表 + messages），否则只进搜索结果
"""
import math
from datetime import datetime

ALGO_VERSION = "v1"
PUSH_THRESHOLD = 0.75

WEIGHTS = {
    "category": 0.35,
    "embedding": 0.25,
    "color_brand": 0.15,
    "spatiotemporal": 0.15,
    "detail": 0.10,
}

# 时空衰减常数：发生时间每差 7 天，衰减到 1/e
TIME_DECAY_DAYS = 7.0


def _norm_color(value: str) -> str:
    """颜色归一：去空白、去尾缀「色」（"黑" == "黑色"）。"""
    v = (value or "").strip()
    if len(v) > 1 and v.endswith("色"):
        v = v[:-1]
    return v


def _norm_brand(value: str) -> str:
    """品牌归一：去空白 + 小写（"Nike" == "nike"）。"""
    return (value or "").strip().lower()


def score_match(
    category: float,
    embedding_cos: float,
    color_brand: float,
    spatiotemporal: float,
    detail: float,
) -> float:
    """五维加权总分；各维度取值统一为 [0, 1]。"""
    return (
        WEIGHTS["category"] * category
        + WEIGHTS["embedding"] * embedding_cos
        + WEIGHTS["color_brand"] * color_brand
        + WEIGHTS["spatiotemporal"] * spatiotemporal
        + WEIGHTS["detail"] * detail
    )


def should_push(score: float) -> bool:
    return score >= PUSH_THRESHOLD


# ---------------------------------------------------------------------------
# 各维度计算器（从 Item 字段提取维度值，均归一到 [0, 1]）
# ---------------------------------------------------------------------------

def dim_category(lost_category: str, found_category: str) -> float:
    """类别一致：完全相等为 1，否则 0。"""
    return 1.0 if (lost_category and lost_category == found_category) else 0.0


def dim_color_brand(
    lost_color: str, found_color: str, lost_brand: str, found_brand: str
) -> float:
    """颜色/品牌匹配：颜色为主（0.6），品牌为辅（0.4）。

    品牌信息缺失（任一为空）时给中性分 0.5，避免信息不足惩罚过重。
    """
    color_score = (
        1.0
        if (lost_color and _norm_color(lost_color) == _norm_color(found_color))
        else 0.0
    )
    if lost_brand and found_brand:
        brand_score = (
            1.0 if _norm_brand(lost_brand) == _norm_brand(found_brand) else 0.0
        )
    else:
        brand_score = 0.5
    return 0.6 * color_score + 0.4 * brand_score


def dim_spatiotemporal(
    lost_at: datetime, found_at: datetime, lost_location: str, found_location: str
) -> float:
    """时空邻近：时间指数衰减（7 天 1/e）为主（0.7），地点相同/包含为辅（0.3）。"""
    delta_days = abs((lost_at - found_at).total_seconds()) / 86400.0
    time_decay = math.exp(-delta_days / TIME_DECAY_DAYS)
    if lost_location and found_location:
        loc_score = (
            1.0
            if (lost_location == found_location
                or lost_location in found_location
                or found_location in lost_location)
            else 0.0
        )
    else:
        loc_score = 0.0
    return 0.7 * time_decay + 0.3 * loc_score


def dim_detail(lost_desc: str, found_desc: str) -> float:
    """描述细节命中：lost 描述字符 bigram 在 found 描述中的命中率（Jaccard 变体）。

    lost 是"主人记得的细节"，found 是"拾者的观察"；
    命中越多细节，越可能是同一件物品。
    """
    if not lost_desc or not found_desc:
        return 0.0

    def bigrams(text: str) -> set[str]:
        t = "".join(text.split())
        return {t[i : i + 2] for i in range(len(t) - 1)} if len(t) > 1 else {t}

    l_grams = bigrams(lost_desc)
    f_grams = bigrams(found_desc)
    if not l_grams:
        return 0.0
    hit = len(l_grams & f_grams)
    return hit / len(l_grams)
