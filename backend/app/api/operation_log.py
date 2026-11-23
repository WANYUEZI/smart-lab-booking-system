from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_admin
from app.models.user import User
from app.schemas.operation_log import OperationLogPageResponse, OperationLogResponse
from app.services import operation_log_service

router = APIRouter(prefix="/operation-log", tags=["操作日志"])


@router.get("/stats")
def get_operation_log_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """日志概览：今日/近7天操作量、失败量、活跃账号（仅管理员）"""
    return Response.success(data=operation_log_service.get_stats(db))


@router.get("/list")
def get_operation_log_list(
    page: int = 1,
    page_size: int = 10,
    action: str = "",
    user_keyword: str = "",
    success: bool | None = Query(None, description="true 成功 / false 失败 / 不传全部"),
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """操作日志分页列表（仅管理员）"""
    result = operation_log_service.get_log_page(
        db, page, page_size, action, user_keyword, success, start_date, end_date
    )
    rows = [
        OperationLogResponse(
            id=r.id,
            user_id=r.user_id,
            username=r.username,
            user_name=r.user_name,
            action=r.action,
            success=r.success,
            ip=r.ip,
            detail=r.detail,
            create_time=r.create_time.strftime("%Y-%m-%d %H:%M:%S") if r.create_time else "",
        )
        for r in result["list"]
    ]
    return Response.success(
        data=OperationLogPageResponse(list=rows, total=result["total"])
    )
