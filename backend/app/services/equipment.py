from sqlalchemy.orm import Session

from app.models.equipment import Equipment
from app.models.lab import Lab
from app.schemas.equipment import (
    EquipmentResponse,
    EquipmentCreateRequest,
    EquipmentUpdateRequest,
)
from app.common.exceptions import BusinessException


def get_equipment_page_list(
    db: Session, page: int, page_size: int, keywords: str | None = None, lab_id: int | None = None
):
    """分页模糊查询设备列表，可按名称搜索、按实验室筛选"""
    query = db.query(Equipment)
    if keywords:
        query = query.filter(Equipment.name.ilike(f"%{keywords}%"))
    if lab_id:
        query = query.filter(Equipment.lab_id == lab_id)

    total = query.count()
    items = (
        query.order_by(Equipment.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    data = []
    for item in items:
        res = EquipmentResponse.model_validate(item)
        res.lab_name = item.lab.name if item.lab else None
        data.append(res)
    return {"list": data, "total": total}


def get_equipment_by_lab(db: Session, lab_id: int):
    """查询某实验室下的全部设备（学生端使用，返回带 lab_name）"""
    items = (
        db.query(Equipment)
        .filter(Equipment.lab_id == lab_id)
        .order_by(Equipment.id.desc())
        .all()
    )
    data = []
    for item in items:
        res = EquipmentResponse.model_validate(item)
        res.lab_name = item.lab.name if item.lab else None
        data.append(res)
    return data


def create_equipment(db: Session, data: EquipmentCreateRequest):
    """新增设备，校验所属实验室存在且设备名不重复"""
    lab = db.query(Lab).filter(Lab.id == data.lab_id).first()
    if not lab:
        raise BusinessException(message="所属实验室不存在")

    exist = (
        db.query(Equipment)
        .filter(Equipment.name == data.name, Equipment.lab_id == data.lab_id)
        .first()
    )
    if exist:
        raise BusinessException(message="该实验室下已存在同名设备")

    equipment = Equipment(**data.model_dump())
    db.add(equipment)
    db.commit()
    db.refresh(equipment)

    res = EquipmentResponse.model_validate(equipment)
    res.lab_name = lab.name
    return res


def update_equipment(db: Session, equipment_id: int, data: EquipmentUpdateRequest):
    """修改设备"""
    equipment = db.query(Equipment).filter(Equipment.id == equipment_id).first()
    if not equipment:
        raise BusinessException(message="实验室设备不存在")

    payload = data.model_dump(exclude_none=True)

    if "lab_id" in payload:
        lab = db.query(Lab).filter(Lab.id == payload["lab_id"]).first()
        if not lab:
            raise BusinessException(message="所属实验室不存在")

    for field, value in payload.items():
        setattr(equipment, field, value)

    db.commit()
    db.refresh(equipment)

    res = EquipmentResponse.model_validate(equipment)
    res.lab_name = equipment.lab.name if equipment.lab else None
    return res


def delete_equipment(db: Session, equipment_id: int):
    """删除设备"""
    equipment = db.query(Equipment).filter(Equipment.id == equipment_id).first()
    if not equipment:
        raise BusinessException(message="实验室设备不存在")
    db.delete(equipment)
    db.commit()
