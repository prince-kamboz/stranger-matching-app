from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models import Report, User

router = APIRouter(prefix="/reports", tags=["reports"])


class ReportCreate(BaseModel):
    reported_id: str
    reason: str
    details: str | None = None
    match_session_id: str | None = None


class ReportResponse(BaseModel):
    id: str
    reporter_id: str
    reported_id: str
    reason: str


@router.post("", response_model=ReportResponse)
def report_user(
    payload: ReportCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportResponse:
    report = Report(
        reporter_id=user.id,
        reported_id=payload.reported_id,
        reason=payload.reason,
        details=payload.details,
        match_session_id=payload.match_session_id,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return ReportResponse(
        id=str(report.id),
        reporter_id=str(report.reporter_id),
        reported_id=str(report.reported_id),
        reason=report.reason,
    )
