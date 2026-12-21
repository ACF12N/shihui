"""ai.qa：AI 特征问答（LLM 优先 → 预置题库降级）。"""
from .generate import generate_from_desc, generate_questions
from .bank import BANK, bank_generate

__all__ = ["generate_questions", "generate_from_desc", "bank_generate", "BANK"]
