"""items 表 Pydantic 入出参。"""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ItemType = Literal["lost", "found"]


class ItemCreate(BaseModel):
    """JSON 发布入参（multipart 由路由层解析后组装）。"""
    type: ItemType
    category: str = Field(default="", max_length=50)
    brand: str = Field(default="", max_length=50)
    color: str = Field(default="", max_length=20)
    description: str = Field(default="", max_length=2000)
    image_path: str | None = Field(default=None, max_length=255)
    location: str = Field(default="", max_length=100)
    occurred_at: datetime


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    type: str
    category: str
    brand: str
    color: str
    description: str
    image_path: str | None
    location: str
    occurred_at: datetime
    status: str
    created_at: datetime
