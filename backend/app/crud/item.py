"""items 表 CRUD：双流发布、筛选查询。"""
from datetime import datetime

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from ..models import Item


def create_item(db: Session, user_id: int, item: Item) -> Item:
    item.user_id = user_id
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def get_item(db: Session, item_id: int) -> Item | None:
    return db.get(Item, item_id)


def list_items(
    db: Session,
    type: str | None = None,
    category: str | None = None,
    location: str | None = None,
    q: str | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[Item]:
    """筛选：type / category / 地点 / 关键词（category+描述+地点 LIKE）。"""
    query = db.query(Item)
    if type:
        query = query.filter(Item.type == type)
    if category:
        query = query.filter(Item.category.contains(category))
    if location:
        query = query.filter(Item.location.contains(location))
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(
                Item.category.like(like),
                Item.description.like(like),
                Item.location.like(like),
            )
        )
    return (
        query.order_by(Item.created_at.desc(), Item.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def distinct_categories(db: Session) -> list[str]:
    """库里出现过的全部类别（含用户自定义），按数量降序——供前端下拉动态化。"""
    rows = (
        db.query(Item.category, func.count(Item.id))
        .group_by(Item.category)
        .order_by(func.count(Item.id).desc())
        .all()
    )
    return [c for c, _ in rows if c]
