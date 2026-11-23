import re

from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.models.holiday import Holiday
from app.schemas.holiday import HolidayCreateRequest, HolidayUpdateRequest

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _check_range(start_date: str, end_date: str):
    if not DATE_RE.match(start_date) or not DATE_RE.match(end_date):
        raise BusinessException(message="日期格式必须是 YYYY-MM-DD")
    if end_date < start_date:
        raise BusinessException(message="结束日期不能早于开始日期")


def get_holiday_page(db: Session, page: int = 1, page_size: int = 10, keyword: str = ""):
    """假期分页列表（按开始日期倒序）"""
    query = db.query(Holiday)
    if keyword:
        query = query.filter(Holiday.name.like(f"%{keyword}%"))

    total = query.count()
    rows = (
        query.order_by(Holiday.start_date.desc(), Holiday.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {"list": rows, "total": total}


def create_holiday(db: Session, data: HolidayCreateRequest):
    name = (data.name or "").strip()
    if not name:
        raise BusinessException(message="假期名称不能为空")
    _check_range(data.start_date, data.end_date)

    holiday = Holiday(name=name, start_date=data.start_date, end_date=data.end_date)
    db.add(holiday)
    db.commit()
    db.refresh(holiday)
    return holiday


def update_holiday(db: Session, holiday_id: int, data: HolidayUpdateRequest):
    holiday = db.query(Holiday).filter(Holiday.id == holiday_id).first()
    if not holiday:
        raise BusinessException(message="假期记录不存在")

    if data.name is not None:
        name = data.name.strip()
        if not name:
            raise BusinessException(message="假期名称不能为空")
        holiday.name = name

    start_date = data.start_date if data.start_date is not None else holiday.start_date
    end_date = data.end_date if data.end_date is not None else holiday.end_date
    _check_range(start_date, end_date)

    holiday.start_date = start_date
    holiday.end_date = end_date

    db.commit()
    db.refresh(holiday)
    return holiday


def delete_holiday(db: Session, holiday_id: int):
    holiday = db.query(Holiday).filter(Holiday.id == holiday_id).first()
    if not holiday:
        raise BusinessException(message="假期记录不存在")
    db.delete(holiday)
    db.commit()


def find_holiday_for_date(db: Session, date_str: str):
    """查某天是否落在某个假期区间内（含起止日），返回命中的假期或 None"""
    return (
        db.query(Holiday)
        .filter(Holiday.start_date <= date_str, Holiday.end_date >= date_str)
        .first()
    )
