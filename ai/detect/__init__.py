# -*- coding: utf-8 -*-
"""ai.detect：YOLO 自动填表 + 类别映射 + 主色判定。

对外两套入口：
- 新：LostItemDetector（类，load/detect/auto_fill）+ coco_map/color_hist 工具
- 旧：detect(img_path) / classify_color / COCO_TO_CATEGORY（backend service 依赖）
"""
from .coco_map import COCO_TO_LOST, LOST_CATEGORIES, map_class, map_class_id
from .color_hist import COLORS, color_confidence, dominant_color
from .detector import (
    COCO_TO_CATEGORY,
    LostItemDetector,
    classify_color,
    detect,
)

__all__ = [
    "COCO_TO_LOST",
    "LOST_CATEGORIES",
    "COLORS",
    "COCO_TO_CATEGORY",
    "LostItemDetector",
    "detect",
    "classify_color",
    "dominant_color",
    "color_confidence",
    "map_class",
    "map_class_id",
]
