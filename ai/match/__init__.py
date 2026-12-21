"""ai.match：五维匹配打分。"""
from .scoring import (
    ALGO_VERSION,
    PUSH_THRESHOLD,
    dim_category,
    dim_color_brand,
    dim_detail,
    dim_spatiotemporal,
    score_match,
    should_push,
)

__all__ = [
    "ALGO_VERSION",
    "PUSH_THRESHOLD",
    "score_match",
    "should_push",
    "dim_category",
    "dim_color_brand",
    "dim_spatiotemporal",
    "dim_detail",
]
