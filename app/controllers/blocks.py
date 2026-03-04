from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models import Block, User

router = APIRouter(prefix="/blocks", tags=["blocks"])


class BlockCreate(BaseModel):
    blocked_id: str


class BlockResponse(BaseModel):
    id: str
    blocker_id: str
    blocked_id: str


@router.post("", response_model=BlockResponse)
def block_user(
    payload: BlockCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BlockResponse:
    row = db.query(Block).filter(
        Block.blocker_id == user.id,
        Block.blocked_id == payload.blocked_id,
    ).first()
    if not row:
        row = Block(blocker_id=user.id, blocked_id=payload.blocked_id)
        db.add(row)
        db.commit()
        db.refresh(row)
    return BlockResponse(
        id=str(row.id),
        blocker_id=str(row.blocker_id),
        blocked_id=str(row.blocked_id),
    )


@router.get("", response_model=list[BlockResponse])
def list_blocks(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[BlockResponse]:
    rows = db.query(Block).filter(Block.blocker_id == user.id).all()
    return [
        BlockResponse(
            id=str(row.id),
            blocker_id=str(row.blocker_id),
            blocked_id=str(row.blocked_id),
        )
        for row in rows
    ]


@router.delete("/{blocked_id}")
def unblock(
    blocked_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    row = db.query(Block).filter(
        Block.blocker_id == user.id,
        Block.blocked_id == blocked_id,
    ).first()
    if row:
        db.delete(row)
        db.commit()
    return {"status": "ok"}
