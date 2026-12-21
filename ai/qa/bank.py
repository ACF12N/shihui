"""按类别预置题库（阶段4.4 降级路径，题目写死）。

四个类别（双肩包/证件/电子/其他）各 3 题；reference_key 指向物品字段，
生成时填充实际值；字段为空时用通用题补齐，保证任何物品都有 3 题、参考答案非空。
"""

# (question 模板, reference_key)
BANK = {
    "双肩包": [
        ("您的背包主要是什么颜色？", "color"),
        ("背包是什么品牌或款式？", "brand"),
        ("背包是在哪里丢失的？", "location"),
    ],
    "证件": [
        ("证件的类型是什么（校园卡/学生证/身份证）？", "category"),
        ("证件是在哪里丢失的？", "location"),
        ("证件大概在当天的什么时段丢失的（上午/下午/晚上）？", "occurred_period"),
    ],
    "电子": [
        ("设备是什么品牌或型号？", "brand"),
        ("设备外观的主要颜色是什么？", "color"),
        ("设备是在哪里丢失的？", "location"),
    ],
    "其他": [
        ("物品的主要颜色是什么？", "color"),
        ("物品是在哪里丢失的？", "location"),
        ("物品大概在当天的什么时段丢失的（上午/下午/晚上）？", "occurred_period"),
    ],
}

# reference 为空时的补齐题池（轮询使用）
FALLBACK_QUESTIONS = [
    ("物品属于什么类别（如：双肩包、雨伞、校园卡）？", "category"),
    ("物品是在哪里被捡到或丢失的？", "location"),
    ("物品的主要颜色是什么？", "color"),
]

# 类别关键词 → 题库类别路由
CATEGORY_ROUTES = [
    (("双肩包", "书包", "背包", "手提包", "提包"), "双肩包"),
    (("校园卡", "学生证", "身份证", "证件", "银行卡", "卡包"), "证件"),
    (("手机", "电脑", "笔记本", "耳机", "平板", "电子", "充电宝", "键盘"), "电子"),
]


def route_bank_key(category: str, description: str = "") -> str:
    """把平台物品类别路由到题库四类。"""
    text = f"{category} {description}"
    for keywords, bank_key in CATEGORY_ROUTES:
        if any(k in text for k in keywords):
            return bank_key
    return "其他"


def _occurred_period(occurred_at) -> str:
    """发生时间 → 上午/下午/晚上。"""
    hour = occurred_at.hour if occurred_at else 12
    if 5 <= hour < 12:
        return "上午"
    if 12 <= hour < 18:
        return "下午"
    return "晚上"


def bank_generate(item) -> list[dict]:
    """从预置题库生成 3 问 + 参考答案。

    item: 具备 category/color/brand/location/occurred_at/description 属性的对象。
    """
    values = {
        "category": (getattr(item, "category", "") or "").strip(),
        "color": (getattr(item, "color", "") or "").strip(),
        "brand": (getattr(item, "brand", "") or "").strip(),
        "location": (getattr(item, "location", "") or "").strip(),
        "occurred_period": _occurred_period(getattr(item, "occurred_at", None)),
        "description": (getattr(item, "description", "") or "").strip(),
    }

    bank_key = route_bank_key(values["category"], values["description"])
    picked: list[dict] = []
    used_fallback = 0
    for question, key in BANK[bank_key]:
        ref = values.get(key, "")
        if ref:
            picked.append({"question": question, "reference": ref})
        else:
            # 该字段缺失 → 从通用题池补
            while used_fallback < len(FALLBACK_QUESTIONS):
                fq, fkey = FALLBACK_QUESTIONS[used_fallback]
                used_fallback += 1
                fref = values.get(fkey, "")
                if fref and all(fq != p["question"] for p in picked):
                    picked.append({"question": fq, "reference": fref})
                    break
    # 仍不足 3 题 → 用描述兜底
    while len(picked) < 3:
        desc = values["description"] or values["category"] or values["color"] or "未知"
        picked.append(
            {"question": "请描述这件物品的一个显著特征。", "reference": desc}
        )
    return picked[:3]
