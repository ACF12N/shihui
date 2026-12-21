"""messages 路由：站内消息（推送/系统）。"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ....core.database import get_db
from ....core.security import get_current_user
from ....models import Message, User
from ....schemas.message import MessageOut

router = APIRouter(prefix="/messages", tags=["messages"])


@router.get("", response_model=list[MessageOut])
def my_messages(
    unread_only: bool = False,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """我的消息列表，按时间倒序；unread_only=true 只看未读。"""
    query = db.query(Message).filter(Message.recipient_id == user.id)
    if unread_only:
        query = query.filter(Message.is_read.is_(False))
    return query.order_by(Message.created_at.desc(), Message.id.desc()).all()


@router.post("/{message_id}/read", response_model=MessageOut)
def mark_read(
    message_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """标记单条消息已读（幂等）；非本人消息 → 404。"""
    message = db.get(Message, message_id)
    if message is None or message.recipient_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="消息不存在"
        )
    if not message.is_read:
        message.is_read = True
        db.commit()
        db.refresh(message)
    return message
