from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.common.response import Response
from app.common.exceptions import BusinessException
from app.database import get_db
from app.dependencies.auth import get_current_user, get_current_admin
from app.models.user import User
from app.schemas.reservation import (
    ReservationCreateRequest,
    ReservationResponse,
    ReservationPageResponse,
    ReservationAuditRequest,
)
from app.services import reservation_service, operation_log_service

router = APIRouter(prefix="/reservation", tags=["预约相关接口"])


@router.post("")
def create_reservation(
    data: ReservationCreateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """提交预约（登录用户）"""
    detail = {
        "lab_id": data.lab_id,
        "equipment_id": data.equipment_id,
        "date": data.date,
        "start_time": data.start_time,
        "end_time": data.end_time,
    }
    try:
        reservation = reservation_service.create_reservation(db, current_user, data)
    except BusinessException as e:
        operation_log_service.log(
            "booking_create",
            success=False,
            detail={**detail, "reason": e.message},
            request=request,
            user=current_user,
        )
        raise
    lab_name = reservation.lab.name if reservation.lab else None
    operation_log_service.log(
        "booking_create",
        detail={**detail, "reservation_id": reservation.id, "lab_name": lab_name},
        request=request,
        user=current_user,
    )
    return Response.success(data=ReservationResponse.model_validate(reservation), message="预约提交成功")


@router.get("/list")
def get_reservation_list(
    page: int = 1,
    page_size: int = 10,
    status: int | None = None,
    mine: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """预约分页列表：mine=True 查自己的预约（我的预约）；
    否则学生只看自己、管理员看全部（审核列表），可按状态筛选"""
    result = reservation_service.get_reservation_page(db, current_user, page, page_size, status, mine)
    data = {
        "list": [ReservationResponse.model_validate(r) for r in result["list"]],
        "total": result["total"],
    }
    return Response.success(data=ReservationPageResponse(**data))


@router.put("/{reservation_id}/cancel")
def cancel_reservation(
    reservation_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """取消预约（本人，待审核/已通过可取消）"""
    reservation_service.cancel_reservation(db, current_user, reservation_id)
    operation_log_service.log(
        "booking_cancel",
        detail={"reservation_id": reservation_id},
        request=request,
        user=current_user,
    )
    return Response.success(message="取消成功")


@router.put("/{reservation_id}/audit")
def audit_reservation(
    reservation_id: int,
    data: ReservationAuditRequest,
    request: Request,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """审核预约（管理员，status: 1通过 2拒绝；access_password 可选，仅通过时写入）"""
    reservation_service.audit_reservation(
        db, current_user, reservation_id, data.status, data.access_password
    )
    operation_log_service.log(
        "booking_audit",
        detail={
            "reservation_id": reservation_id,
            "status": data.status,
            "result": "通过" if data.status == 1 else "拒绝",
            "access_password_set": bool(data.access_password) if data.status == 1 else False,
        },
        request=request,
        user=current_user,
    )
    return Response.success(message="审核完成")
