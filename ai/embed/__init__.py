"""ai.embed：sentence-transformers 语义向量检索。"""
from .embedder import embed, is_available, semantic_rank, force_degrade

__all__ = ["embed", "semantic_rank", "is_available", "force_degrade"]
