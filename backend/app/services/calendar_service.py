# -*- coding: utf-8 -*-
"""预约月历：按月汇总某实验室的课表占用和预约情况"""

import calendar
from datetime import date

from sqlalchemy.orm import Session

from app.models.course import CourseSchedule
from app.models.holiday import Holiday
from app.models.lab import Lab
from app.models.reservation import Reservation
from app.services import course_service


def _iter_dates(year: int, month: int):
    _, days = calendar.monthrange(year, month)
    for day in range(1, days + 1):
        yield date(year, month, day)


def get_month_view(db: Session, lab_id: int, year: int, month: int):
    lab = db.query(Lab).filter(Lab.id == lab_id).first()
    if not lab:
        raise ValueError("实验室不存在")
    if not (1 <= month <= 12):
        raise ValueError("月份必须在 1-12")
    if not (2000 <= year <= 2100):
        raise ValueError("年份不合法")

    start = date(year, month, 1).isoformat()
    end = date(year, month, calendar.monthrange(year, month)[1]).isoformat()

    holidays = (
        db.query(Holiday)
        .filter(Holiday.start_date <= end, Holiday.end_date >= start)
        .all()
    )
    holiday_map = {}
    for h in holidays:
        for day in _iter_dates(year, month):
            day_str = day.isoformat()
            if h.start_date <= day_str <= h.end_date:
                holiday_map[day_str] = h.name

    courses = (
        db.query(CourseSchedule)
        .filter(
            CourseSchedule.lab_id == lab_id,
            CourseSchedule.start_date <= end,
            CourseSchedule.end_date >= start,
        )
        .all()
    )

    reservations = (
        db.query(Reservation)
        .filter(
            Reservation.lab_id == lab_id,
            Reservation.date >= start,
            Reservation.date <= end,
            Reservation.status.in_([0, 1]),
        )
        .order_by(Reservation.start_time)
        .all()
    )
    res_map = {}
    for r in reservations:
        res_map.setdefault(r.date, []).append(
            {
                "id": r.id,
                "user_name": r.user.name if r.user else None,
                "equipment_id": r.equipment_id,
                "equipment_name": r.equipment.name if r.equipment else None,
                "start_time": r.start_time,
                "end_time": r.end_time,
                "people_count": r.people_count or 1,
                "status": r.status,
                "remark": r.remark,
            }
        )

    period_times = course_service.get_period_times(db)
    days = []
    for day in _iter_dates(year, month):
        day_str = day.isoformat()
        weekday = day.isoweekday()
        day_courses = [
            {
                "period": c.period,
                "course_name": c.course_name,
                "teacher": c.teacher,
                "start_time": period_times.get(c.period, ("", ""))[0],
                "end_time": period_times.get(c.period, ("", ""))[1],
            }
            for c in courses
            if c.weekday == weekday and c.start_date <= day_str <= c.end_date
        ]
        day_courses.sort(key=lambda x: x["period"])
        day_res = res_map.get(day_str, [])
        approved = [r for r in day_res if r["status"] == 1]
        pending = [r for r in day_res if r["status"] == 0]
        days.append(
            {
                "date": day_str,
                "weekday": weekday,
                "holiday_name": holiday_map.get(day_str),
                "courses": day_courses,
                "reservations": day_res,
                "approved_count": len(approved),
                "pending_count": len(pending),
                "approved_people": sum(r["people_count"] for r in approved),
            }
        )

    return {
        "lab": {
            "id": lab.id,
            "name": lab.name,
            "capacity": lab.capacity,
            "open_time": lab.open_time,
            "close_time": lab.close_time,
        },
        "year": year,
        "month": month,
        "periods": [
            {"period": p, "start_time": rng[0], "end_time": rng[1]}
            for p, rng in sorted(period_times.items())
        ],
        "days": days,
    }
