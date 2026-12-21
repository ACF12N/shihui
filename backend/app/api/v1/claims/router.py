"""claims 路由：发起认领 / 提交答案 / 管理员确认 / 我的认领。

安全：出参 qa_snapshot 经 QaEntryOut 过滤，绝不携带 reference（参考答案）。
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ....core.database import get_db
from ....core.security import get_current_user, require_role
from ....crud.claim import (
    answer_claim,
    confirm_claim,
    create_claim,
    get_claim,
    list_claims_by_user,
)
from ....models import Claim, User
from ....schemas.claim import ClaimAnswer, ClaimCreate, ClaimOut

router = APIRouter(prefix="/claims", tags=["claims"])


@router.post("", response_model=ClaimOut, status_code=status.HTTP_201_CREATED)
def create_claim_ep(
    data: ClaimCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """对 found 物品发起认领：生成三问特征问题快照，status=pending。"""
    if user.role != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="仅学生角色可发起认领",
        )
    return create_claim(db, user.id, data)


@router.post("/{claim_id}/answer", response_model=ClaimOut)
def answer_claim_ep(
    claim_id: int,
    data: ClaimAnswer,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """提交三问答案：全过 → pending_admin；任一错 → rejected。"""
    claim = get_claim(db, claim_id)
    if claim is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="认领记录不存在")
    if claim.claimant_id != user.id and user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="只能回答自己的认领")
    return answer_claim(db, claim, data.answers)


@router.post("/{claim_id}/confirm", response_model=ClaimOut)
def confirm_claim_ep(
    claim_id: int,
    admin: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    """管理员确认：pending_admin → granted，物品状态 → 已认领。"""
    claim = get_claim(db, claim_id)
    if claim is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="认领记录不存在")
    return confirm_claim(db, claim)


@router.get("", response_model=list[ClaimOut])
def my_claims(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """我的认领列表（认领人视角）。"""
    if user.role == "admin":
        return db.query(Claim).order_by(Claim.id.desc()).all()
    return list_claims_by_user(db, user.id)
