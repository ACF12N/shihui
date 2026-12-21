"""语义向量检索（阶段4.2）。

设计纪律（任务书 4.2）：
- 关键词命中优先，未命中走向量 Top-3（由 service 层调度，本模块只管向量）。
- 模型加载/下载失败 → 一切入口返回 None，调用方降级纯关键词。
"""
import os
from pathlib import Path

# 优先国内镜像（仅当未显式配置时）
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")

# 本地模型目录优先（离线部署/演示），缺失则回退 hub 在线下载
_LOCAL_MODEL_DIR = Path(__file__).resolve().parent / "model_local"
MODEL_NAME = (
    str(_LOCAL_MODEL_DIR)
    if (_LOCAL_MODEL_DIR / "model.safetensors").exists()
    else "paraphrase-multilingual-MiniLM-L12-v2"
)

_model = None
_load_failed = False


def _get_model():
    global _model, _load_failed
    if _load_failed:
        return None
    if _model is not None:
        return _model
    try:
        from sentence_transformers import SentenceTransformer

        _model = SentenceTransformer(MODEL_NAME)
        return _model
    except Exception:
        _load_failed = True
        return None


def embed(texts: list[str]):
    """向量化文本列表（L2 归一化）；降级返回 None。"""
    model = _get_model()
    if model is None:
        return None
    try:
        return model.encode(list(texts), normalize_embeddings=True)
    except Exception:
        return None


def semantic_rank(query: str, docs: list[str], top_k: int = 3):
    """返回 [(语料下标, 余弦相似度)] 按分数降序，最多 top_k 条。

    降级（模型不可用/编码失败）→ None，调用方回退关键词搜索。
    """
    model = _get_model()
    if model is None:
        return None
    if not docs:
        return []
    try:
        import numpy as np

        q_vec = model.encode([query], normalize_embeddings=True)[0]
        d_vecs = model.encode(docs, normalize_embeddings=True)
        sims = d_vecs @ q_vec
        order = np.argsort(-sims)[:top_k]
        return [(int(i), float(sims[i])) for i in order]
    except Exception:
        return None


def is_available() -> bool:
    return _get_model() is not None


def force_degrade():
    """测试/演示用：强制进入降级态（模拟模型下载失败）。"""
    global _load_failed
    _load_failed = True
