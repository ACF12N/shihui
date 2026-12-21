# -*- coding: utf-8 -*-
"""pytest 用例：主色判定、COCO 映射、样张检出与 auto_fill。"""
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))

from coco_map import COCO_TO_LOST, map_class          # noqa: E402
from color_hist import COLORS, dominant_color         # noqa: E402
from detector import LostItemDetector                 # noqa: E402

SAMPLES = PKG / "samples"

# 纯色 BGR -> 期望主色
PURE_COLORS = [
    ("黑", (0, 0, 0)),
    ("白", (255, 255, 255)),
    ("红", (0, 0, 255)),
    ("蓝", (255, 0, 0)),
    ("绿", (0, 255, 0)),
    ("黄", (0, 255, 255)),
    ("棕", (19, 69, 139)),
    ("灰", (128, 128, 128)),
    ("粉", (210, 200, 255)),
    ("紫", (220, 60, 160)),
]

# 样张文件 -> 期望失物类别（中文）
EXPECTED = {
    "backpack.jpg": "双肩包",
    "umbrella.jpg": "雨伞",
    "cup.jpg": "水杯",
    "cellphone.jpg": "手机",
    "book.jpg": "书本",
    "laptop.jpg": "笔记本电脑",
}

_detector = LoadedDetector = None


def _get_detector():
    global _detector, LoadedDetector
    if _detector is None:
        _detector = LostItemDetector()
        LoadedDetector = _detector.load()
    return _detector, LoadedDetector


@pytest.mark.parametrize("name,bgr", PURE_COLORS, ids=[c[0] for c in PURE_COLORS])
def test_dominant_color_pure(name, bgr):
    img = np.full((160, 200, 3), bgr, dtype=np.uint8)
    got = dominant_color(img, (0, 0, 200, 160))
    assert got == name, "pure %s -> %s" % (name, got)


def test_coco_map_has_nineteen_entries():
    assert len(COCO_TO_LOST) == 19
    assert map_class("backpack") == "双肩包"
    assert map_class("cell phone") == "手机"
    assert map_class("suitcase") == "行李箱"
    assert map_class("teddy bear") == "毛绒玩偶"
    assert map_class("person") is None
    assert map_class("car") is None


def test_coco_map_values_unique_and_keys_official():
    """映射值不重复；所有 key 都必须是官方 COCO names 中的类别。"""
    values = list(COCO_TO_LOST.values())
    dup = [v for v in set(values) if values.count(v) > 1]
    assert not dup, "重复的映射值: %s" % dup
    det, loaded = _get_detector()
    if not loaded:
        pytest.skip("weights missing")
    official = set(det.names.values())
    missing = [k for k in COCO_TO_LOST if k not in official]
    assert not missing, "不在官方 names 中的 key: %s" % missing


def test_all_colors_are_known():
    assert set(COLORS) == {"黑", "白", "红", "蓝", "绿", "黄", "棕", "灰", "粉", "紫"}


def test_weights_load():
    det, loaded = _get_detector()
    assert loaded is True, "weights not loaded: %s" % det.last_error


@pytest.mark.parametrize("fname,expected", sorted(EXPECTED.items()))
def test_sample_detected(fname, expected):
    det, loaded = _get_detector()
    if not loaded:
        pytest.skip("weights missing")
    path = SAMPLES / fname
    assert path.is_file(), "missing sample %s" % path
    img = cv2.imread(str(path))
    assert img is not None
    dets = det.detect(img)
    assert dets, "no detection on %s" % fname
    cats = [d["category"] for d in dets]
    assert expected in cats, "expected %s, got %s" % (expected, cats)


@pytest.mark.parametrize("fname,expected", sorted(EXPECTED.items()))
def test_auto_fill(fname, expected):
    det, loaded = _get_detector()
    if not loaded:
        pytest.skip("weights missing")
    img = cv2.imread(str(SAMPLES / fname))
    out = det.auto_fill(img)
    assert isinstance(out, dict)
    assert out["category"] == expected, out
    assert out["color"] in COLORS
    assert 0.0 < out["conf"] <= 1.0


def test_auto_fill_returns_none_on_blank():
    det, loaded = _get_detector()
    if not loaded:
        pytest.skip("weights missing")
    blank = np.full((480, 640, 3), 127, dtype=np.uint8)
    assert det.auto_fill(blank) is None


def test_auto_fill_returns_none_when_weights_missing(tmp_path, monkeypatch):
    monkeypatch.setenv("YOLO_WEIGHTS", str(tmp_path / "nope.pt"))
    det = LostItemDetector()
    assert det.load() is False
    blank = np.full((64, 64, 3), 127, dtype=np.uint8)
    assert det.auto_fill(blank) is None
