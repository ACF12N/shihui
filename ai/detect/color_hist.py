# -*- coding: utf-8 -*-
"""bbox 区域 OpenCV 直方图判主色 -> 黑/白/红/蓝/绿/黄/棕/灰/粉/紫。

做法：裁剪 bbox -> 长边超 160px 就缩（省算力并抑制噪声）-> HSV -> 按互斥掩码给每个
像素打 0-9 的颜色码 -> 取像素数最多的桶为主色。掩码互斥，所以不依赖条件优先级。
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

import cv2
import numpy as np

# 主色表（固定顺序，下标即类别码）
COLORS: Tuple[str, ...] = ("黑", "白", "红", "蓝", "绿", "黄", "棕", "灰", "粉", "紫")
BLACK, WHITE, RED, BLUE, GREEN, YELLOW, BROWN, GRAY, PINK, PURPLE = range(10)

# 分桶阈值（OpenCV HSV：H 0-179, S 0-255, V 0-255）
V_BLACK = 50        # V < 50 判黑
S_NEUTRAL = 45      # S < 45 判无彩色（白/灰）
V_WHITE = 190       # 无彩色且 V >= 190 判白，否则判灰
S_PINK = 140        # 红相位里 S < S_PINK 且 V > V_PINK 判粉
V_PINK = 165
MAX_SIDE = 160      # 裁剪图长边上限

# 背景抑制：检测框边缘环近白占比 >= BG_FRAC 时，说明框里混进了大片纯白背景，
# 改用框内中心 CENTER_RATIO 区域取色（撑开的伞、手持物这类"大框小物"才会触发）。
BG_V = 195          # 边缘环像素 V >= BG_V 且 S <= BG_S 视为近白背景
BG_S = 40
BG_FRAC = 0.80      # 边缘环近白占比阈值
RING_RATIO = 0.12   # 边缘环厚度 = 短边 * RING_RATIO
CENTER_RATIO = 0.60 # 触发背景抑制后取中心区域的边长比例


def _clip_box(xyxy: Sequence[float], w: int, h: int) -> Optional[Tuple[int, int, int, int]]:
    """把 xyxy 裁到图像范围内，返回 (x1, y1, x2, y2)；空框返回 None。"""
    if xyxy is None or len(xyxy) < 4:
        return None
    x1, y1, x2, y2 = (float(v) for v in xyxy[:4])
    if not all(np.isfinite([x1, y1, x2, y2])):
        return None
    ix1 = max(0, int(np.floor(min(x1, x2))))
    iy1 = max(0, int(np.floor(min(y1, y2))))
    ix2 = min(w, int(np.ceil(max(x1, x2))))
    iy2 = min(h, int(np.ceil(max(y1, y2))))
    if ix2 - ix1 < 1 or iy2 - iy1 < 1:
        return None
    return ix1, iy1, ix2, iy2


def _label_hsv(hsv: np.ndarray) -> np.ndarray:
    """把 HSV 图逐像素打成 0-9 的颜色码；各掩码互斥。"""
    h = hsv[..., 0].astype(np.int32)
    s = hsv[..., 1].astype(np.int32)
    v = hsv[..., 2].astype(np.int32)

    colored = (v >= V_BLACK) & (s >= S_NEUTRAL)
    neutral = (v >= V_BLACK) & (s < S_NEUTRAL)
    red_hue = (h < 8) | (h >= 172)
    pinkish = (s < S_PINK) & (v > V_PINK)

    conditions = [
        v < V_BLACK,
        neutral & (v >= V_WHITE),
        neutral & (v < V_WHITE),
        colored & red_hue & ~pinkish,
        colored & red_hue & pinkish,
        colored & (h >= 8) & (h < 20),
        colored & (h >= 20) & (h < 35),
        colored & (h >= 35) & (h < 85),
        colored & (h >= 85) & (h < 125),
        colored & (h >= 125) & (h < 150),
        colored & (h >= 150) & (h < 172),
    ]
    choices = [BLACK, WHITE, GRAY, RED, PINK, BROWN, YELLOW, GREEN, BLUE, PURPLE, PINK]
    # 掩码互斥，default 只是防御性兜底
    return np.select(conditions, choices, default=GRAY).astype(np.uint8)


def _ring_is_plain_white(crop: np.ndarray) -> bool:
    """crop 边缘环近白占比是否 >= BG_FRAC（环厚 = 短边 * RING_RATIO）。"""
    ch, cw = crop.shape[:2]
    if ch < 4 or cw < 4:
        return False
    t = max(1, int(round(min(ch, cw) * RING_RATIO)))
    mask = np.zeros((ch, cw), dtype=bool)
    mask[:t, :] = True
    mask[-t:, :] = True
    mask[:, :t] = True
    mask[:, -t:] = True
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    s = hsv[..., 1].astype(np.int32)
    v = hsv[..., 2].astype(np.int32)
    near_white = (v >= BG_V) & (s <= BG_S)
    return float(near_white[mask].mean()) >= BG_FRAC


def _center_crop(crop: np.ndarray) -> np.ndarray:
    """取 crop 中心 CENTER_RATIO 区域（总边长比例）。"""
    ch, cw = crop.shape[:2]
    ih = max(1, int(round(ch * CENTER_RATIO)))
    iw = max(1, int(round(cw * CENTER_RATIO)))
    y1 = max(0, (ch - ih) // 2)
    x1 = max(0, (cw - iw) // 2)
    out = crop[y1:y1 + ih, x1:x1 + iw]
    return out if out.size else crop


def color_histogram(img_bgr: np.ndarray, xyxy: Sequence[float]) -> Optional[np.ndarray]:
    """返回该 bbox 区域 10 类颜色的像素直方图（长度 10）；无有效像素返回 None。"""
    if img_bgr is None or not isinstance(img_bgr, np.ndarray) or img_bgr.size == 0:
        return None
    h, w = img_bgr.shape[:2]
    box = _clip_box(xyxy, w, h)
    if box is None:
        return None
    x1, y1, x2, y2 = box
    crop = img_bgr[y1:y2, x1:x2]
    if crop.size == 0:
        return None
    if _ring_is_plain_white(crop):
        crop = _center_crop(crop)

    ch, cw = crop.shape[:2]
    long_side = max(ch, cw)
    if long_side > MAX_SIDE:
        scale = MAX_SIDE / float(long_side)
        crop = cv2.resize(
            crop,
            (max(1, int(round(cw * scale))), max(1, int(round(ch * scale)))),
            interpolation=cv2.INTER_AREA,
        )

    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    codes = _label_hsv(hsv)
    return np.bincount(codes.ravel(), minlength=len(COLORS)).astype(np.int64)


def dominant_color(img_bgr: np.ndarray, xyxy: Sequence[float]) -> Optional[str]:
    """bbox 区域主色，取值见 COLORS；无有效像素返回 None。"""
    hist = color_histogram(img_bgr, xyxy)
    if hist is None or hist.sum() == 0:
        return None
    return COLORS[int(np.argmax(hist))]


def color_confidence(img_bgr: np.ndarray, xyxy: Sequence[float]) -> Optional[float]:
    """主色占比（0-1）= 直方图最大值 / 总像素数；无有效像素返回 None。"""
    hist = color_histogram(img_bgr, xyxy)
    if hist is None:
        return None
    total = float(hist.sum())
    if total <= 0:
        return None
    return float(hist.max() / total)


def color_breakdown(img_bgr: np.ndarray, xyxy: Sequence[float]) -> Optional[List[Tuple[str, int]]]:
    """返回 [(颜色, 像素数), ...] 按像素数降序；无有效像素返回 None。"""
    hist = color_histogram(img_bgr, xyxy)
    if hist is None:
        return None
    order = np.argsort(hist)[::-1]
    return [(COLORS[int(i)], int(hist[int(i)])) for i in order if hist[int(i)] > 0]
