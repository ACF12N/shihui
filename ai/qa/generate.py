"""AI 特征问答生成（阶段4.4）：只有真主知道的 3 问 + 参考答案。

策略（任务书规定）：
- 平台有 LLM 调用入口（环境变量 LLM_API_URL + LLM_API_KEY）→ 优先用它生成
- 未配置 / 调用失败 → 降级为按类别预置题库（qa/bank.py，写死）
- 任何路径都保证返回 3 问；绝不抛异常
"""
import json
import os

from .bank import bank_generate

PROMPT_TEMPLATE = (
    "你是校园失物招领平台的特征问答生成器。根据下面的拾物描述，"
    "生成 3 个'只有真正失主才能答对'的特征问题及参考答案。"
    "要求：问题简短，参考答案是短词（颜色/地点/品牌/类别/时段等），"
    '严格输出 JSON 数组，格式：[{{"question": "...", "reference": "..."}}]，共 3 个对象。\n'
    "拾物描述：{desc}\n类别：{category}\n颜色：{color}\n地点：{location}"
)


def _llm_generate(item) -> list[dict] | None:
    """平台 LLM 入口（OpenAI 兼容 chat completions）；未配置/失败 → None。"""
    api_url = os.getenv("LLM_API_URL", "").strip()
    api_key = os.getenv("LLM_API_KEY", "").strip()
    model = os.getenv("LLM_MODEL", "gpt-3.5-turbo").strip()
    if not api_url or not api_key:
        return None
    try:
        import urllib.request

        desc = f"{getattr(item, 'description', '')} {getattr(item, 'category', '')}".strip()
        payload = json.dumps(
            {
                "model": model,
                "messages": [
                    {
                        "role": "user",
                        "content": PROMPT_TEMPLATE.format(
                            desc=desc or "未知物品",
                            category=getattr(item, "category", "") or "未知",
                            color=getattr(item, "color", "") or "未知",
                            location=getattr(item, "location", "") or "未知",
                        ),
                    }
                ],
                "temperature": 0.3,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            api_url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
        # 兼容 ```json 包裹
        content = content.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        qs = json.loads(content)
        result = [
            {"question": str(q["question"]).strip(), "reference": str(q["reference"]).strip()}
            for q in qs
        ]
        if len(result) == 3 and all(r["question"] and r["reference"] for r in result):
            return result
        return None
    except Exception:
        return None


def generate_questions(item) -> list[dict]:
    """生成 3 问 + 参考答案：LLM 优先 → 预置题库降级。"""
    llm_qs = _llm_generate(item)
    if llm_qs:
        return llm_qs
    return bank_generate(item)


def generate_from_desc(item_desc: str, category: str = "", color: str = "",
                       location: str = "", occurred_at=None) -> list[dict]:
    """任务书签名 generate(item_desc)：字符串描述直转（兼容纯文本调用方）。"""

    class _Desc:
        pass

    obj = _Desc()
    obj.description = item_desc
    obj.category = category
    obj.color = color
    obj.brand = ""
    obj.location = location
    obj.occurred_at = occurred_at
    return generate_questions(obj)
