from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.services import calendar_service

router = APIRouter(prefix="/calendar", tags=["预约月历"])


@router.get("/month")
def get_month(
    lab_id: int = Query(...),
    year: int = Query(...),
    month: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """某实验室某月的日历数据（课表占用 + 预约情况）"""
    try:
        data = calendar_service.get_month_view(db, lab_id, year, month)
    except ValueError as e:
        raise BusinessException(message=str(e))
    return Response.success(data=data)
