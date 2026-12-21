"""后端 → ai.detect 桥接层。

- 动态把项目根加入 sys.path，使 backend 可导入 ai 包（部署时 ai/ 与 backend/ 同容器）。
- 任何失败透传 None：前端拿到 null 即回退手动填表。
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]  # backend/app/service → shihui
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def run_detect(img_path) -> dict | None:
    try:
        from ai.detect.detector import detect

        return detect(img_path)
    except Exception:
        return None
