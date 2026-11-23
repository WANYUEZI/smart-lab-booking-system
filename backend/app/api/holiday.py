from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_user, get_current_admin
from app.models.user import User
from app.schemas.holiday import (
    HolidayCreateRequest,
    HolidayPageResponse,
    HolidayResponse,
    HolidayUpdateRequest,
)
from app.services import holiday_service, operation_log_service

router = APIRouter(prefix="/holiday", tags=["假期设置"])


@router.get("/list")
def get_holiday_list(
    page: int = 1,
    page_size: int = 10,
    keyword: str = "",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """假期列表（登录即可读，学生预约时需要判断假期）"""
    result = holiday_service.get_holiday_page(db, page, page_size, keyword)
    data = {
        "list": [HolidayResponse.model_validate(h) for h in result["list"]],
        "total": result["total"],
    }
    return Response.success(data=HolidayPageResponse(**data))


@router.post("")
def create_holiday(
    data: HolidayCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """新增假期（仅管理员）"""
    holiday = holiday_service.create_holiday(db, data)
    operation_log_service.log(
        "holiday_create",
        detail={
            "holiday_id": holiday.id,
            "name": holiday.name,
            "start_date": holiday.start_date,
            "end_date": holiday.end_date,
        },
        request=request,
        user=current_user,
    )
    return Response.success(data=HolidayResponse.model_validate(holiday), message="新增成功")


@router.put("/{holiday_id}")
def update_holiday(
    holiday_id: int,
    data: HolidayUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """修改假期（仅管理员）"""
    holiday = holiday_service.update_holiday(db, holiday_id, data)
    operation_log_service.log(
        "holiday_update",
        detail={
            "holiday_id": holiday_id,
            "fields": data.model_dump(exclude_none=True),
        },
        request=request,
        user=current_user,
    )
    return Response.success(data=HolidayResponse.model_validate(holiday), message="修改成功")


@router.delete("/{holiday_id}")
def delete_holiday(
    holiday_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """删除假期（仅管理员）"""
    holiday_service.delete_holiday(db, holiday_id)
    operation_log_service.log(
        "holiday_delete",
        detail={"holiday_id": holiday_id},
        request=request,
        user=current_user,
    )
    return Response.success(message="删除成功")
