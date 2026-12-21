"""claims 表 CRUD + 认领状态机。

状态机（合法流转唯一，其余一律 409）：
    pending --answer 全对--> pending_admin --confirm(admin)--> granted
    pending --answer 任一错--> rejected（终态）
    rejected 之后须重新发起认领（新 claim 记录）
"""
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from ..models import Claim, Item, User
from ..schemas.claim import ClaimCreate
from ..service.claim_questions import (
    check_answer,
    generate_claim_questions,
)

# 认领频控与信用惩戒（演示参数，可调）
MAX_CLAIM_ATTEMPTS = 3  # 同一 (物品, 认领人) 最多发起 3 次认领
WRONG_ANSWER_PENALTY = 5  # 答错一次扣信用分，下限 0


def get_claim(db: Session, claim_id: int) -> Claim | None:
    return db.get(Claim, claim_id)


def create_claim(db: Session, claimant_id: int, data: ClaimCreate) -> Claim:
    """对 found 物品发起认领：生成三问快照，status=pending。"""
    item = db.get(Item, data.item_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="物品不存在")
    if item.type != "found":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="只能对拾物（found）发起认领",
        )
    if item.status != "待认领":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"物品当前状态为 {item.status}，不可认领",
        )
    existing = (
        db.query(Claim)
        .filter(Claim.item_id == item.id, Claim.claimant_id == claimant_id)
        .all()
    )
    if any(c.status == "pending" for c in existing):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="已有待处理的认领，请先作答或等待处理",
        )
    if len(existing) >= MAX_CLAIM_ATTEMPTS:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"同一物品最多认领 {MAX_CLAIM_ATTEMPTS} 次，请联系管理员处理",
        )
    claim = Claim(
        item_id=item.id,
        claimant_id=claimant_id,
        qa_snapshot=generate_claim_questions(item),
        status="pending",
    )
    db.add(claim)
    db.commit()
    db.refresh(claim)
    return claim


def answer_claim(db: Session, claim: Claim, answers: list[str]) -> Claim:
    """提交三问答案：全对 → pending_admin（item→认领中）；任一错 → rejected（item 不变）。"""
    if claim.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"非法流转：当前状态 {claim.status} 不可提交答案（仅 pending 可答）",
        )
    qa: list[dict] = claim.qa_snapshot or []
    if len(answers) != len(qa):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"需回答 {len(qa)} 个问题，收到 {len(answers)} 个",
        )

    all_correct = True
    for entry, ans in zip(qa, answers):
        correct = check_answer(ans, entry.get("reference", ""))
        entry["answer"] = ans
        entry["correct"] = correct
        if not correct:
            all_correct = False

    if all_correct:
        claim.status = "pending_admin"
        item = db.get(Item, claim.item_id)
        item.status = "认领中"
    else:
        claim.status = "rejected"
        # 信用惩戒：答错扣分（下限 0），威慑恶意试错
        claimant = db.get(User, claim.claimant_id)
        if claimant is not None:
            claimant.credit_score = max(
                0, (claimant.credit_score or 0) - WRONG_ANSWER_PENALTY
            )

    db.commit()
    db.refresh(claim)
    return claim


def confirm_claim(db: Session, claim: Claim) -> Claim:
    """管理员确认交割：pending_admin → granted，item → 已认领。"""
    if claim.status != "pending_admin":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"非法流转：当前状态 {claim.status} 不可确认（仅 pending_admin 可确认）",
        )
    claim.status = "granted"
    item = db.get(Item, claim.item_id)
    item.status = "已认领"
    db.commit()
    db.refresh(claim)
    return claim


def list_claims_by_user(db: Session, user_id: int) -> list[Claim]:
    return (
        db.query(Claim)
        .filter(Claim.claimant_id == user_id)
        .order_by(Claim.created_at.desc(), Claim.id.desc())
        .all()
    )
