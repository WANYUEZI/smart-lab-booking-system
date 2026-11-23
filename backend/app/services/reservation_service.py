from datetime import date, datetime
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.models.equipment import Equipment
from app.models.holiday import Holiday
from app.models.lab import Lab
from app.models.reservation import Reservation
from app.models.user import User
from app.schemas.reservation import ReservationCreateRequest
from app.common.exceptions import BusinessException
from app.services import course_service


def _auto_finish_expired(db: Session):
    """自动处理已过期的预约：
    - 待审核(0) 且过期 → 已取消(3)
    - 已通过(1) 且过期 → 已完成(4)
    判断标准：日期早于今天，或今天且结束时间已过"""
    today = date.today().isoformat()
    now_time = datetime.now().strftime("%H:%M")
    expired = (
        db.query(Reservation)
        .filter(
            Reservation.status.in_([0, 1]),
            or_(
                Reservation.date < today,
                and_(Reservation.date == today, Reservation.end_time < now_time),
            ),
        )
        .all()
    )
    for r in expired:
        r.status = 4 if r.status == 1 else 3
    if expired:
        db.commit()


def create_reservation(db: Session, current_user: User, data: ReservationCreateRequest):
    """提交预约：校验实验室/设备，检查时段冲突，默认状态为待审核(0)"""
    # 校验实验室存在
    lab = db.query(Lab).filter(Lab.id == data.lab_id).first()
    if not lab:
        raise BusinessException(message="实验室不存在")

    # 校验设备存在且属于该实验室
    if data.equipment_id:
        equipment = (
            db.query(Equipment)
            .filter(
                Equipment.id == data.equipment_id,
                Equipment.lab_id == data.lab_id,
            )
            .first()
        )
        if not equipment:
            raise BusinessException(message="设备不存在或不属于该实验室")

    # 校验结束时间不早于开始时间
    if data.start_time >= data.end_time:
        raise BusinessException(message="结束时间必须晚于开始时间")

    # 预约人数：至少 1 人，且不能超过实验室人数上限（capacity 为空或 0 时不限制）
    people_count = data.people_count or 1
    if people_count < 1:
        raise BusinessException(message="预约人数至少为 1 人")
    if lab.capacity and people_count > lab.capacity:
        raise BusinessException(message=f"预约人数不能超过实验室人数上限 {lab.capacity} 人")

    # 不能预约已过期的时间段：日期不能早于今天；选今天时结束时间必须晚于当前时间
    today = date.today().isoformat()
    now_time = datetime.now().strftime("%H:%M")
    if data.date < today:
        raise BusinessException(message="不能预约已过期的日期")
    if data.date == today and data.end_time <= now_time:
        raise BusinessException(message="不能预约已过期的时间段")

    # 放假期间（含起止日）所有实验室一律不可预约
    holiday = (
        db.query(Holiday)
        .filter(Holiday.start_date <= data.date, Holiday.end_date >= data.date)
        .first()
    )
    if holiday:
        raise BusinessException(
            message=f"{data.date} 在「{holiday.name}」放假期间（{holiday.start_date} 至 {holiday.end_date}），不能预约"
        )

    # 课表占用：该实验室在这个星期几的第几节已被课程占用
    conflicts = course_service.get_conflicts(
        db, data.lab_id, data.date, data.start_time, data.end_time
    )
    if conflicts:
        course = conflicts[0]
        rng = course_service.get_period_times(db).get(course.period)
        time_text = f"{rng[0]}-{rng[1]}" if rng else ""
        raise BusinessException(
            message=(
                f"该时段与课表冲突：{course.course_name}"
                f"（{course_service.WEEKDAY_TEXT.get(course.weekday, '')} 第{course.period}节 {time_text}）"
                "，不能预约"
            )
        )

    # 校验预约时间在实验室开放时间内
    if lab.open_time and data.start_time < lab.open_time:
        raise BusinessException(message=f"开始时间不能早于开放时间 {lab.open_time}")
    if lab.close_time and data.end_time > lab.close_time:
        raise BusinessException(message=f"结束时间不能晚于关闭时间 {lab.close_time}")

    # 时段冲突检查：同一实验室/设备在同一日期时间段内，存在待审核或已通过的预约
    query = db.query(Reservation).filter(
        Reservation.lab_id == data.lab_id,
        Reservation.date == data.date,
        Reservation.status.in_([0, 1]),  # 0待审核 1已通过
        Reservation.start_time < data.end_time,
        Reservation.end_time > data.start_time,
    )
    if data.equipment_id:
        # 约设备时：同一台设备被占，或整间实验室被占，都算冲突
        query = query.filter(
            or_(
                Reservation.equipment_id == data.equipment_id,
                Reservation.equipment_id.is_(None),
            )
        )
    else:
        query = query.filter(Reservation.equipment_id.is_(None))  # 只预约实验室

    if query.first():
        raise BusinessException(message="该时段已预约")

    reservation = Reservation(
        user_id=current_user.id,
        lab_id=data.lab_id,
        equipment_id=data.equipment_id,
        date=data.date,
        start_time=data.start_time,
        end_time=data.end_time,
        people_count=people_count,
        remark=data.remark,
        status=0,
    )
    db.add(reservation)
    db.commit()
    db.refresh(reservation)
    return reservation


def _to_response(db: Session, r: Reservation):
    """组装预约响应：补 user_name / lab_name / equipment_name / type"""
    from app.schemas.reservation import ReservationResponse

    res = ReservationResponse.model_validate(r)
    if r.user:
        res.user_name = r.user.name
        res.user_phone = r.user.phone
    if r.lab:
        res.lab_name = r.lab.name
    if r.equipment:
        res.equipment_name = r.equipment.name
    res.type = "设备" if r.equipment_id else "实验室"
    return res


def get_reservation_page(
    db: Session,
    current_user: User,
    page: int,
    page_size: int,
    status: int | None = None,
    mine: bool = False,
):
    """分页查询预约：mine=True 时只看当前用户自己（我的预约）；
    否则学生只看自己，管理员看全部（审核列表），可按状态筛选"""
    # 查询前先自动处理已过期的预约（待审核→已取消，已通过→已完成）
    _auto_finish_expired(db)

    query = db.query(Reservation)
    # mine=True：我的预约，强制只看自己
    # 否则：非管理员只看自己，管理员看全部
    if mine or current_user.role != "admin":
        query = query.filter(Reservation.user_id == current_user.id)
    if status is not None:
        query = query.filter(Reservation.status == status)

    total = query.count()
    items = (
        query.order_by(Reservation.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {"list": [_to_response(db, r) for r in items], "total": total}


def cancel_reservation(db: Session, current_user: User, reservation_id: int):
    """本人取消预约：只能取消待审核(0)或已通过(1)的预约"""
    reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not reservation:
        raise BusinessException(message="预约记录不存在")

    # 只能取消自己的预约（管理员可代取消，但教程按本人）
    if reservation.user_id != current_user.id:
        raise BusinessException(message="只能取消自己的预约")

    if reservation.status not in (0, 1):
        raise BusinessException(message="当前状态不可取消")

    reservation.status = 3  # 已取消
    db.commit()
    return reservation


def audit_reservation(
    db: Session,
    current_user: User,
    reservation_id: int,
    status: int,
    access_password: str | None = None,
):
    """管理员审核预约：status 1通过 2拒绝，只能审核待审核(0)的；
    通过时可填写门禁密码，预约人登录后在"我的预约"里能看到"""
    if current_user.role != "admin":
        raise BusinessException(message="无权限访问")

    reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not reservation:
        raise BusinessException(message="预约记录不存在")

    if reservation.status != 0:
        raise BusinessException(message="只能审核待审核的预约")

    if status not in (1, 2):
        raise BusinessException(message="审核状态不合法")

    if status == 1 and access_password is not None:
        access_password = access_password.strip()
        if len(access_password) > 50:
            raise BusinessException(message="门禁密码不能超过 50 个字符")
        reservation.access_password = access_password or None

    reservation.status = status
    db.commit()
    return reservation
