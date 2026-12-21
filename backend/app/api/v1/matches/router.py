"""matches 路由：当前用户相关的匹配结果列表。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ....core.database import get_db
from ....core.security import get_current_user
from ....models import Item, Match, User
from ....schemas.match import MatchOut

router = APIRouter(prefix="/matches", tags=["matches"])


@router.get("", response_model=list[MatchOut])
def my_matches(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """与当前用户发布的物品相关的匹配记录（失主/拾者双向可见）。"""
    my_item_ids = [i.id for i in db.query(Item.id).filter(Item.user_id == user.id).all()]
    if not my_item_ids:
        return []
    return (
        db.query(Match)
        .filter(
            (Match.item_id_lost.in_(my_item_ids)) | (Match.item_id_found.in_(my_item_ids))
        )
        .order_by(Match.score.desc(), Match.id.desc())
        .all()
    )
