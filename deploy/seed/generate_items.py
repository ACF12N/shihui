"""阶段5.2 模拟数据生成：50–100 条虚构校园失物数据。

合规红线（任务书 0.2）：
- 全部虚构：人物一律"同学甲/乙/丙…"化名，卡片号一律虚构号段；
- 不出现任何真实学号、姓名、手机号、身份证号、门牌住址。

覆盖：类别（双肩包/雨伞/校园卡/水杯/耳机/笔记本）× 地点（图书馆/食堂/教室/宿舍）× 近 7 天。
状态分布：大多数待认领，少量已认领/超期入库，便于管理端统计演示。

用法（在 backend 目录下）：
    python ..\\deploy\\seed\\generate_items.py            # 默认写入 SQLite ./shihui.db
    python ..\\deploy\\seed\\generate_items.py --check   # 追加抽查 10 条（v5-2）
"""
import argparse
import hashlib
import random
import sys
import os
from datetime import datetime, timedelta

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, BACKEND_DIR)

from passlib.context import CryptContext  # noqa: E402

from app.core.database import Base, SessionLocal, engine  # noqa: E402
import app.models  # noqa: F401,E402
from app.models import Item, User  # noqa: E402

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ── 虚构素材池（全部为演示数据） ────────────────────────────────────────────
CATEGORIES = {
    "双肩包": {
        "colors": ["黑色", "蓝色", "灰色", "红色", "绿色"],
        "brands": ["虚构品牌A", "虚构品牌B", "", ""],
        "desc": [
            "在{loc}发现一个{color}{cat}，包内有课本若干，请失主尽快认领（同学甲遗失）",
            "捡到{color}{cat}一个，外侧有一个卡通挂饰，交至代收点（同学乙转交）",
            "{cat}落在{loc}座位上，内有水杯一把、文具袋一个（虚构信息）",
        ],
    },
    "雨伞": {
        "colors": ["黑色", "蓝色", "红色", "黄色", "紫色"],
        "brands": ["虚构品牌C", "", ""],
        "desc": [
            "在{loc}门口伞架上发现{color}长柄{cat}一把，已挂失物架",
            "拾到{color}折叠{cat}，伞面有条纹图案（虚构描述）",
            "{color}{cat}被遗落在{loc}餐桌旁（同学丙所见）",
        ],
    },
    "校园卡": {
        "colors": ["白色", "蓝色"],
        "brands": [""],
        "desc": [
            "拾到校园卡一张（卡号尾号 8888，虚构号段），卡面无照片磨损",
            "在{loc}捡到校园卡（卡号尾号 6666，虚构号段），已交值班老师（虚构情节）",
            "校园卡（卡号尾号 9999，虚构号段）落在{loc}，请卡主速来认领",
        ],
    },
    "水杯": {
        "colors": ["白色", "黑色", "粉色", "银色"],
        "brands": ["虚构品牌D", "虚构品牌E", ""],
        "desc": [
            "在{loc}拾到{color}保温{cat}一个，杯身有贴纸（虚构特征）",
            "{color}{cat}落在{loc}窗台，内有茶包（虚构）",
            "捡到{color}{cat}，杯盖为竹制（同学丁捡到，虚构）",
        ],
    },
    "耳机": {
        "colors": ["白色", "黑色"],
        "brands": ["虚构品牌F", "虚构品牌G", ""],
        "desc": [
            "在{loc}捡到{color}无线{cat}一副，充电盒有划痕（虚构特征）",
            "{color}{cat}落在{loc}插座旁充电，无人认领（虚构）",
            "拾到{color}头戴式{cat}，已交至代收点（同学戊转交）",
        ],
    },
    "笔记本": {
        "colors": ["银色", "深灰色", "黑色"],
        "brands": ["虚构品牌H", "虚构品牌I", ""],
        "desc": [
            "在{loc}捡到{color}{cat}电脑一台，桌贴有课程表贴纸（虚构特征）",
            "{color}{cat}电脑遗落在{loc}插座旁，电源线一并保管（虚构）",
            "拾到{color}{cat}电脑，开机有密码锁，无法联系失主（虚构情节）",
        ],
    },
}

LOCATIONS = ["图书馆三楼", "图书馆自习区", "食堂一楼", "食堂二楼", "教学楼A栋201", "教学楼B栋105", "宿舍楼下快递架", "宿舍公共自习室"]

DEMO_STUDENTS = [
    ("demo_stu_01", "同学甲"),
    ("demo_stu_02", "同学乙"),
    ("demo_stu_03", "同学丙"),
    ("demo_stu_04", "同学丁"),
    ("demo_stu_05", "同学戊"),
    ("demo_stu_06", "同学己"),
]

STATUS_POOL = (
    ["待认领"] * 70 + ["已认领"] * 12 + ["超期入库"] * 8 + ["认领中"] * 10
)  # 抽样分布


def _lostize_desc(desc: str) -> str:
    """把拾物措辞改写为失主视角（lost 流专用）。"""
    return (
        desc.replace("拾到", "不慎丢失")
        .replace("捡到", "不慎丢失")
        .replace("发现", "丢失")
        .replace("被遗落", "不慎遗落")
        .replace("请失主尽快认领", "如有拾到请与我联系")
        .replace("请卡主速来认领", "如有拾到请与我联系")
        .replace("已交至代收点", "可能落在代收点")
        .replace("已交值班老师", "可能落在值班处")
        .replace("无人认领", "遍寻未果")
    )


def build_items(count: int) -> list[Item]:
    items = []
    now = datetime.now()
    for i in range(count):
        cat = random.choice(list(CATEGORIES.keys()))
        meta = CATEGORIES[cat]
        color = random.choice(meta["colors"])
        brand = random.choice(meta["brands"])
        loc = random.choice(LOCATIONS)
        desc = random.choice(meta["desc"]).format(loc=loc, color=color, cat=cat)
        type_ = random.choice(["found", "found", "lost"])  # 拾物:寻物 = 2:1
        if type_ == "lost":
            desc = _lostize_desc(desc)
        occurred = now - timedelta(
            days=random.randint(0, 6),
            hours=random.randint(8, 20),
            minutes=random.randint(0, 59),
        )
        status = random.choice(STATUS_POOL)
        if type_ == "lost":
            status = "待认领"  # 寻物启事没有状态流转（仅 found 流走状态机）
        items.append(
            Item(
                user_id=0,  # 发布人稍后分配
                type=type_,
                category=cat,
                brand=brand,
                color=color,
                description=desc,
                image_path=None,
                location=loc,
                occurred_at=occurred.replace(microsecond=0),
                status=status,
            )
        )
    return items


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=72, help="生成条数（50-100）")
    parser.add_argument("--check", action="store_true", help="抽查 10 条验证无真实个人信息")
    args = parser.parse_args()
    count = max(50, min(100, args.count))

    random.seed(20261210)  # 可复现演示数据
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # 1) 虚构学生账号（昵称一律化名；合规：不存真实学号）
        students = []
        for username, nickname in DEMO_STUDENTS:
            u = db.query(User).filter(User.username == username).first()
            if not u:
                u = User(
                    username=username,
                    password_hash=pwd_ctx.hash("Passw0rd!"),
                    student_no_hash=hashlib.sha256(f"demo-{username}".encode()).hexdigest(),
                    nickname=nickname,
                    role="student",
                )
                db.add(u)
                db.flush()
            students.append(u)
        db.commit()

        # 2) 生成 items（幂等：已有种子数据时跳过，不重复堆叠）
        existing = db.query(Item).count()
        if existing >= 50:
            print(f"已有 {existing} 条 items，无需重复生成（--count 可强制清空后重建，此处保持幂等）")
        else:
            items = build_items(count)
            for idx, it in enumerate(items):
                it.user_id = random.choice(students).id
                db.add(it)
            db.commit()
            print(f"生成 {len(items)} 条虚构失物数据")

        # 3) 统计输出（v5-2 前半：items count 在 50–100）
        total = db.query(Item).count()
        print(f"items count = {total}")
        assert 50 <= total <= 100, f"条数 {total} 超出 50-100 范围"
        by_cat = dict(
            db.query(Item.category)
            .order_by(Item.category)
            .all()
        ) if False else {}
        rows = db.query(Item.category).all()
        from collections import Counter
        cat_counter = Counter(r[0] for r in rows)
        print("按类别分布:", dict(cat_counter))
        rows2 = db.query(Item.status).all()
        print("按状态分布:", dict(Counter(r[0] for r in rows2)))

        # 4) 抽查 10 条（v5-2 后半：无任何真实个人信息）
        print()
        print("== 随机抽查 10 条（验证无真实个人信息） ==")
        sample = db.query(Item).order_by(Item.id.desc()).limit(10).all()
        forbidden = ["1[3-9]\\d{9}", "\\d{17}[0-9Xx]", "身份证"]
        import re
        for it in sample:
            text = f"{it.category}|{it.brand}|{it.description}|{it.location}"
            bad = any(re.search(p, text) for p in forbidden)
            flag = "!!疑似敏感!!" if bad else "OK"
            print(f"  #{it.id} [{it.type}/{it.status}] {text} → {flag}")
            assert not bad, "发现疑似真实个人信息，必须修复"
        print("抽查通过：10/10 无手机号/身份证号等真实个人信息")

        # 5) 登录账号提示（演示用）
        print()
        print("演示账号：demo_stu_01 ~ demo_stu_06 / 密码 Passw0rd!（全部虚构）")
    finally:
        db.close()


if __name__ == "__main__":
    main()
