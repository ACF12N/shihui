"""claims 表 Pydantic 入出参。

注意：qa_snapshot 中的 reference（参考答案）仅服务端比对使用，
任何出参都不得携带，防止冒领者试探答案。
"""
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ClaimCreate(BaseModel):
    item_id: int


class ClaimAnswer(BaseModel):
    answers: list[str] = Field(min_length=1)


class QaEntryOut(BaseModel):
    """下发前端的三问快照：只含问题与作答结果，不含参考答案。"""
    question: str
    answer: str | None = None
    correct: bool | None = None


class ClaimOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_id: int
    claimant_id: int
    # 经 QaEntryOut 验证过滤：reference（参考答案）绝不外发
    qa_snapshot: list[QaEntryOut] | None
    proof_image: str | None
    status: str
    created_at: datetime
