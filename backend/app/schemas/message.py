"""messages 表 Pydantic 出参。"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    recipient_id: int
    type: str
    content: str
    is_read: bool
    created_at: datetime
