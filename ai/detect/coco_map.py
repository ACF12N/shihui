# -*- coding: utf-8 -*-
"""COCO 80 类 -> 校园失物品类映射。

只覆盖失物场景关心的品类；未映射的 COCO 类（person / car / dog ...）返回 None，
由调用方决定是否回退到手动填表。
"""

from __future__ import annotations

from typing import Dict, Optional, Sequence, Tuple

# COCO 官方类别名（ultralytics 官方 yolov8*.pt 的 model.names 键）-> 失物品类
COCO_TO_LOST: Dict[str, str] = {
    "backpack": "双肩包",
    "handbag": "手提包",
    "umbrella": "雨伞",
    "laptop": "笔记本电脑",
    "cell phone": "手机",
    "bottle": "水瓶",
    "cup": "水杯",
    "book": "书本",
    "scissors": "剪刀",
    "clock": "钟表",
    "suitcase": "行李箱",
    "sports ball": "运动球类",
    "tennis racket": "网球拍",
    "skateboard": "滑板",
    "frisbee": "飞盘",
    "kite": "风筝",
    "mouse": "鼠标",
    "keyboard": "键盘",
    "teddy bear": "毛绒玩偶",
}

# 失物品类清单（供表单下拉、报告排序使用），顺序与 COCO_TO_LOST 插入序一致
LOST_CATEGORIES: Tuple[str, ...] = tuple(COCO_TO_LOST.values())


def map_class(coco_name: Optional[str]) -> Optional[str]:
    """COCO 类别名 -> 失物品类；未映射返回 None。"""
    if not coco_name:
        return None
    return COCO_TO_LOST.get(str(coco_name).strip().lower())


def map_class_id(cls_id: int, names: Dict[int, str]) -> Optional[str]:
    """COCO 类别 id -> 失物品类；未映射返回 None。"""
    try:
        return map_class(names[int(cls_id)])
    except (KeyError, IndexError, TypeError, ValueError):
        return None


def is_lost_item(coco_name: Optional[str]) -> bool:
    """该 COCO 类别是否属于失物品类。"""
    return map_class(coco_name) is not None


def all_categories() -> Sequence[str]:
    """返回全部失物品类（副本）。"""
    return list(LOST_CATEGORIES)
