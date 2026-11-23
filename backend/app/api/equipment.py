from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.models.user import User
from app.database import get_db
from app.dependencies.auth import get_current_admin
from app.schemas.equipment import (
    EquipmentResponse,
    EquipmentCreateRequest,
    EquipmentUpdateRequest,
    EquipmentPageResponse,
)
from app.common.response import Response
from app.services import equipment as equipment_service
from app.services import operation_log_service

router = APIRouter(prefix="/equipment", tags=["设备管理"])


@router.get("/list")
def get_equipment_list(
    page: int = 1,
    page_size: int = 10,
    keywords: str | None = None,
    lab_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """设备分页列表（仅管理员）"""
    result = equipment_service.get_equipment_page_list(db, page, page_size, keywords, lab_id)
    data = {
        "list": result["list"],
        "total": result["total"],
    }
    return Response.success(data=EquipmentPageResponse(**data))


@router.post("")
def create_equipment(
    data: EquipmentCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """新增设备（仅管理员）"""
    equipment = equipment_service.create_equipment(db, data)
    operation_log_service.log(
        "equipment_create",
        detail={"equipment_id": equipment.id, "name": equipment.name, "lab_id": equipment.lab_id},
        request=request,
        user=current_user,
    )
    return Response.success(data=EquipmentResponse.model_validate(equipment), message="新增成功")


@router.put("/{equipment_id}")
def update_equipment(
    equipment_id: int,
    data: EquipmentUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """修改设备（仅管理员）"""
    equipment = equipment_service.update_equipment(db, equipment_id, data)
    operation_log_service.log(
        "equipment_update",
        detail={"equipment_id": equipment_id, "fields": data.model_dump(exclude_none=True)},
        request=request,
        user=current_user,
    )
    return Response.success(data=EquipmentResponse.model_validate(equipment), message="修改成功")


@router.delete("/{equipment_id}")
def delete_equipment(
    equipment_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """删除设备（仅管理员）"""
    equipment_service.delete_equipment(db, equipment_id)
    operation_log_service.log(
        "equipment_delete",
        detail={"equipment_id": equipment_id},
        request=request,
        user=current_user,
    )
    return Response.success(message="删除成功")
