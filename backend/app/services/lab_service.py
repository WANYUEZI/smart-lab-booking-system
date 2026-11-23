from sqlalchemy.orm import Session

from app.models.lab import Lab
from app.schemas.lab import LabCreateRequest, LabUpdateRequest
from app.common.exceptions import BusinessException


def get_lab_page(db: Session, page: int, page_size: int, name: str = ""):
    """分页查询实验室列表"""
    query = db.query(Lab)
    if name:
        query = query.filter(Lab.name.like(f"%{name}%"))

    total = query.count()
    labs = (
        query.order_by(Lab.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {"list": labs, "total": total}


def get_lab_by_id(db: Session, lab_id: int):
    """按 id 查询单个实验室"""
    lab = db.query(Lab).filter(Lab.id == lab_id).first()
    if not lab:
        raise BusinessException(message="实验室不存在")
    return lab


def create_lab(db: Session, data: LabCreateRequest):
    """新增实验室"""
    lab = Lab(
        name=data.name,
        location=data.location,
        capacity=data.capacity,
        open_time=data.open_time,
        close_time=data.close_time,
        description=data.description,
        img=data.img,
        status=data.status,
    )
    db.add(lab)
    db.commit()
    db.refresh(lab)
    return lab


def update_lab(db: Session, lab_id: int, data: LabUpdateRequest):
    """修改实验室"""
    lab = db.query(Lab).filter(Lab.id == lab_id).first()
    if not lab:
        raise BusinessException(message="实验室不存在")

    if data.name is not None:
        lab.name = data.name
    if data.location is not None:
        lab.location = data.location
    if data.capacity is not None:
        lab.capacity = data.capacity
    if data.open_time is not None:
        lab.open_time = data.open_time
    if data.close_time is not None:
        lab.close_time = data.close_time
    if data.description is not None:
        lab.description = data.description
    if data.img is not None:
        lab.img = data.img
    if data.status is not None:
        lab.status = data.status

    db.commit()
    db.refresh(lab)
    return lab


def delete_lab(db: Session, lab_id: int):
    """删除实验室"""
    lab = db.query(Lab).filter(Lab.id == lab_id).first()
    if not lab:
        raise BusinessException(message="实验室不存在")
    db.delete(lab)
    db.commit()
