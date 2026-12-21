"""认领三问快照生成（阶段4.4 升级：ai/qa 模块接管）。

- LLM 入口（环境变量 LLM_API_URL/LLM_API_KEY）优先；
- 未配置/失败 → 按类别预置题库（ai/qa/bank.py，写死）；
- 参考答案存服务端，任何 API 出参不得携带 reference（防冒领者试探）。
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]  # backend/app/service → shihui
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def generate_claim_questions(item) -> list[dict]:
    """生成 3 个特征问题 + 参考答案（ai/qa 模块）。"""
    try:
        from ai.qa.generate import generate_questions

        qs = generate_questions(item)
        if qs and len(qs) == 3:
            return qs
    except Exception:
        pass
    # 兜底：结构化字段直出（保证认领流程永不中断）
    return [
        {"question": "您认领的物品属于什么类别？", "reference": item.category or "未分类"},
        {"question": "物品的主要颜色是什么？", "reference": item.color or "未知"},
        {"question": "物品是在哪个地点丢失/被捡到的？", "reference": item.location or "未知"},
    ]


def normalize_answer(text: str) -> str:
    """归一化作答：去首尾/中间空白、统一小写。"""
    return "".join((text or "").split()).lower()


def check_answer(answer: str, reference: str) -> bool:
    """短答案严格匹配；长参考（描述类）允许包含匹配。"""
    a, r = normalize_answer(answer), normalize_answer(reference)
    if not a or not r:
        return False
    if len(r) <= 12:
        return a == r
    # 长文本参考答案：作答的关键片段出现在参考里即算命中
    return a in r
