# -*- coding: utf-8 -*-
"""拍照登记自动填表：YOLO 物品检测 + 类别映射 + 主色判定。

用法::

    from detector import LostItemDetector

    det = LostItemDetector()
    if det.load():                      # 找到权重才为 True
        items = det.detect(img_bgr)     # list[{"cls","conf","xyxy","category","color"}]
    auto = det.auto_fill(img_bgr)       # {"category","color","conf"} | None

auto_fill 在模型缺失或推理失败时返回 None，不抛异常，供调用方回退手动填表。
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union

import numpy as np

try:  # 既支持包内相对导入，也支持把本目录加进 sys.path 后直接 import
    from .coco_map import COCO_TO_LOST, map_class
    from .color_hist import dominant_color
except ImportError:  # pragma: no cover
    from coco_map import COCO_TO_LOST, map_class
    from color_hist import dominant_color

# 查找权重时依次读取的环境变量
WEIGHT_ENV_VARS = ("YOLO_WEIGHTS", "SHIHUI_YOLO_WEIGHTS", "DETECT_WEIGHTS")
# 优先 yolov8s.pt，其次 yolov8n.pt
WEIGHT_FILENAMES = ("yolov8s.pt", "yolov8n.pt")


def _dedupe(paths: List[Path]) -> List[Path]:
    """按出现顺序去重。"""
    seen = set()
    out: List[Path] = []
    for p in paths:
        key = str(p)
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


class LostItemDetector:
    """COCO 预训练 YOLOv8 检测器 + 失物类别映射 + 主色判定。

    Parameters
    ----------
    weights : 权重路径；None 时由 load() 自动查找（设了环境变量就只认环境变量，否则 同目录 weights/ -> 同目录 -> cwd）
    conf : 置信度阈值
    iou : NMS IoU 阈值
    device : 'cpu' / '0' / None(自动)
    """

    def __init__(
        self,
        weights: Union[str, Path, None] = None,
        conf: float = 0.25,
        iou: float = 0.45,
        device: Optional[str] = None,
    ) -> None:
        self._explicit_weights = weights
        self.conf = float(conf)
        self.iou = float(iou)
        self.device = device
        self.model: Any = None
        self.names: Dict[int, str] = {}
        self.weights_path: Optional[str] = None
        self.last_error: Optional[str] = None

    # ------------------------------------------------------------------ #
    # 权重查找
    # ------------------------------------------------------------------ #
    @staticmethod
    def _iter_candidates() -> List[Path]:
        """按优先级返回候选权重路径（去重，保持顺序）。

        环境变量一旦设置就只认它：显式指定的权重不存在时直接判失败，
        不静默回退到同目录的其它模型（否则会加载到与调用方意图不符的权重）。
        没设任何环境变量时才按 同目录 weights/ -> 同目录 -> cwd 回退查找。
        """
        base = Path(__file__).resolve().parent
        env_candidates: List[Path] = []

        for key in WEIGHT_ENV_VARS:
            value = os.environ.get(key)
            if value:
                p = Path(value).expanduser()
                # 环境变量可以给文件，也可以给目录
                if p.is_dir():
                    for name in WEIGHT_FILENAMES:
                        env_candidates.append(p / name)
                else:
                    env_candidates.append(p)
        if env_candidates:
            return _dedupe(env_candidates)

        candidates: List[Path] = []
        for name in WEIGHT_FILENAMES:
            candidates.append(base / "weights" / name)
            candidates.append(base / name)
        cwd = Path.cwd()
        for name in WEIGHT_FILENAMES:
            candidates.append(cwd / name)
        return _dedupe(candidates)

    def find_weights(self) -> Optional[Path]:
        """返回第一个真实存在的权重文件；找不到返回 None（不联网下载）。"""
        if self._explicit_weights is not None:
            p = Path(self._explicit_weights).expanduser()
            return p if p.is_file() else None
        for c in self._iter_candidates():
            if c.is_file():
                return c
        return None

    def load(self, weights: Union[str, Path, None] = None) -> bool:
        """加载权重。成功返回 True；失败返回 False 并把原因记进 last_error，不抛异常。"""
        if weights is not None:
            self._explicit_weights = weights
        if self.model is not None and weights is None:
            return True

        path = self.find_weights()
        if path is None:
            env_set = [k for k in WEIGHT_ENV_VARS if os.environ.get(k)]
            if env_set:
                self.last_error = (
                    "环境变量 %s 指向的权重不存在: %s"
                    % (env_set[0], os.environ.get(env_set[0]))
                )
            else:
                self.last_error = (
                    "未找到 YOLO 权重；候选来源=同目录 weights/yolov8s.pt、yolov8n.pt"
                )
            return False

        try:
            from ultralytics import YOLO
        except Exception as exc:  # ultralytics 未安装
            self.last_error = "import ultralytics 失败: %r" % (exc,)
            return False

        try:
            model = YOLO(str(path))
        except Exception as exc:
            self.last_error = "加载权重失败 %s: %r" % (path, exc)
            self.model = None
            return False

        self.model = model
        self.names = dict(model.names)
        self.weights_path = str(path)
        self.last_error = None
        return True

    @property
    def available(self) -> bool:
        """权重是否已加载。"""
        return self.model is not None

    # ------------------------------------------------------------------ #
    # 推理
    # ------------------------------------------------------------------ #
    def detect(self, img_bgr: np.ndarray) -> List[Dict[str, Any]]:
        """对 BGR 图做检测。

        Returns
        -------
        list of dict
            {"cls": int, "conf": float, "xyxy": [x1,y1,x2,y2],
             "cls_name": str, "category": str|None, "color": str|None}

        Raises
        ------
        RuntimeError  模型未加载；ValueError 图为空。
        """
        if img_bgr is None or not isinstance(img_bgr, np.ndarray) or img_bgr.size == 0:
            raise ValueError("img_bgr 为空或不是 ndarray")
        if self.model is None and not self.load():
            raise RuntimeError(self.last_error or "模型未加载")
        if len(img_bgr.shape) == 2:  # 灰度图转 BGR
            img_bgr = np.stack([img_bgr] * 3, axis=-1)
        elif img_bgr.shape[2] == 4:  # BGRA -> BGR
            img_bgr = img_bgr[:, :, :3]

        results = self.model.predict(
            source=img_bgr,
            conf=self.conf,
            iou=self.iou,
            verbose=False,
            device=self.device,
        )
        r = results[0]
        boxes = getattr(r, "boxes", None)
        if boxes is None or len(boxes) == 0:
            return []

        xyxy = boxes.xyxy.detach().cpu().numpy()
        confs = boxes.conf.detach().cpu().numpy()
        cls_ids = boxes.cls.detach().cpu().numpy().astype(int)

        out: List[Dict[str, Any]] = []
        for (x1, y1, x2, y2), conf, cls_id in zip(xyxy, confs, cls_ids):
            cls_id = int(cls_id)
            cls_name = self.names.get(cls_id, str(cls_id))
            box = [float(x1), float(y1), float(x2), float(y2)]
            out.append(
                {
                    "cls": cls_id,
                    "conf": round(float(conf), 4),
                    "xyxy": box,
                    "cls_name": cls_name,
                    "category": map_class(cls_name),
                    "color": dominant_color(img_bgr, box),
                }
            )
        # 置信度降序，方便调用方取第一条
        out.sort(key=lambda d: d["conf"], reverse=True)
        return out

    def auto_fill(self, img_bgr: np.ndarray) -> Optional[Dict[str, Any]]:
        """自动填表入口：返回 {"category","color","conf"}；失败返回 None（不抛异常）。"""
        try:
            items = self.detect(img_bgr)
        except Exception as exc:
            self.last_error = "auto_fill 推理失败: %r" % (exc,)
            return None

        best: Optional[Dict[str, Any]] = None
        for it in items:
            if it["category"] is None:
                continue  # 未映射到失物品类的检出（人、车、狗...）不用于填表
            if best is None or it["conf"] > best["conf"]:
                best = it
        if best is None:
            self.last_error = "无失物品类检出"
            return None
        return {
            "category": best["category"],
            "color": best["color"],
            "conf": best["conf"],
        }


def _main() -> int:  # pragma: no cover - 命令行冒烟测试
    import sys

    if len(sys.argv) < 2:
        print("usage: detector.py <image> [weights]")
        return 2
    import cv2

    img = cv2.imread(sys.argv[1])
    det = LostItemDetector(weights=sys.argv[2] if len(sys.argv) > 2 else None)
    if not det.load():
        print("WEIGHTS MISSING:", det.last_error)
        return 1
    print("weights:", det.weights_path)
    for it in det.detect(img):
        print(it)
    print("auto_fill:", det.auto_fill(img))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(_main())

# ---------------------------------------------------------------------------
# 兼容层：backend/app/service/detect.py 依赖的模块级入口（旧接口保持不变）
# ---------------------------------------------------------------------------
COCO_TO_CATEGORY = COCO_TO_LOST  # 旧名，与 COCO_TO_LOST 是同一对象

_shared_detector: Optional[LostItemDetector] = None


def _get_shared() -> LostItemDetector:
    """模块级单例：后端每次请求复用同一已加载模型。"""
    global _shared_detector
    if _shared_detector is None:
        _shared_detector = LostItemDetector()
    return _shared_detector


def detect(img_path) -> Optional[Dict[str, Any]]:
    """路径入口（service/detect.py 调用）：读图 -> auto_fill；任何失败返回 None。"""
    try:
        import cv2

        img = cv2.imread(str(img_path))
        if img is None:
            return None
        return _get_shared().auto_fill(img)
    except Exception:
        return None


def classify_color(bgr_roi: np.ndarray) -> str:
    """兼容旧接口：对整块 ROI 直接判主色。"""
    if bgr_roi is None or getattr(bgr_roi, "size", 0) == 0:
        return ""
    h, w = bgr_roi.shape[:2]
    return dominant_color(bgr_roi, (0, 0, w, h)) or ""
