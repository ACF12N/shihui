"""matches 表 Pydantic 出参。"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class MatchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_id_lost: int
    item_id_found: int
    score: float
    algo_version: str
    pushed: bool
    created_at: datetime
