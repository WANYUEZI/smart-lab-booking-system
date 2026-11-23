from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.models.user import User
from app.database import get_db
from app.dependencies.auth import get_current_user, get_current_admin
from app.schemas.lab import (
    LabResponse,
    LabCreateRequest,
    LabUpdateRequest,
    LabPageResponse,
)
from app.schemas.equipment import EquipmentResponse
from app.common.response import Response
from app.services import lab_service
from app.services import equipment as equipment_service
from app.services import operation_log_service

router = APIRouter(prefix="/lab", tags=["实验室管理"])


@router.get("/student/list")
def get_student_lab_list(
    page: int = 1,
    page_size: int = 12,
    name: str = "",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """学生端实验室列表（登录即可）"""
    result = lab_service.get_lab_page(db, page, page_size, name)
    data = {
        "list": [LabResponse.model_validate(l) for l in result["list"]],
        "total": result["total"],
    }
    return Response.success(data=LabPageResponse(**data))


@router.get("/student/{lab_id}")
def get_student_lab_detail(
    lab_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """学生端实验室详情 + 设备列表（登录即可）"""
    lab = lab_service.get_lab_by_id(db, lab_id)
    equipments = equipment_service.get_equipment_by_lab(db, lab_id)
    data = {
        "lab": LabResponse.model_validate(lab),
        "equipments": [EquipmentResponse.model_validate(e) for e in equipments],
    }
    return Response.success(data=data)


@router.get("/list")
def get_lab_list(
    page: int = 1,
    page_size: int = 10,
    name: str = "",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """实验室列表（仅管理员）"""
    result = lab_service.get_lab_page(db, page, page_size, name)
    data = {
        "list": [LabResponse.model_validate(l) for l in result["list"]],
        "total": result["total"],
    }
    return Response.success(data=LabPageResponse(**data))


@router.post("")
def create_lab(
    data: LabCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """新增实验室（仅管理员）"""
    lab = lab_service.create_lab(db, data)
    operation_log_service.log(
        "lab_create",
        detail={"lab_id": lab.id, "name": lab.name, "location": lab.location},
        request=request,
        user=current_user,
    )
    return Response.success(data=LabResponse.model_validate(lab), message="新增成功")


@router.put("/{lab_id}")
def update_lab(
    lab_id: int,
    data: LabUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """修改实验室（仅管理员）"""
    lab = lab_service.update_lab(db, lab_id, data)
    operation_log_service.log(
        "lab_update",
        detail={"lab_id": lab_id, "fields": data.model_dump(exclude_none=True)},
        request=request,
        user=current_user,
    )
    return Response.success(data=LabResponse.model_validate(lab), message="修改成功")


@router.delete("/{lab_id}")
def delete_lab(
    lab_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """删除实验室（仅管理员）"""
    lab_service.delete_lab(db, lab_id)
    operation_log_service.log(
        "lab_delete",
        detail={"lab_id": lab_id},
        request=request,
        user=current_user,
    )
    return Response.success(message="删除成功")
