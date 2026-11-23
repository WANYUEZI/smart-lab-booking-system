# -*- coding: utf-8 -*-
"""AI 助手可调用的工具（Tool Calling）

只做查询，不写数据：查实验室、查设备、查某天占用、查我的预约。
每个工具的返回值统一转成 JSON 字符串，直接塞回给大模型。
"""

import json
from datetime import date, datetime

from sqlalchemy.orm import Session

from app.models.equipment import Equipment
from app.models.holiday import Holiday
from app.models.lab import Lab
from app.models.reservation import Reservation
from app.models.user import User
from app.services import course_service, reservation_service

# 预约状态文案（0待审核 1已通过 2已拒绝 3已取消 4已过期）
STATUS_TEXT = {0: "待审核", 1: "已通过", 2: "已拒绝", 3: "已取消", 4: "已过期"}

# 给大模型看的工具定义（OpenAI tools 格式）
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "query_labs",
            "description": "查询实验室列表，可看名称、位置、容纳人数、开放时间、是否开放。用户问有哪些实验室、某实验室在哪、几点开门时用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                        "description": "实验室名称关键词，比如“计算机”“化学”。不填表示查全部",
                    }
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "query_lab_devices",
            "description": "查询某个实验室里有哪些设备，含名称、型号、数量、是否可用。用户问某实验室有什么设备时用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "lab_name": {"type": "string", "description": "实验室名称，比如“计算机实验室”"}
                },
                "required": ["lab_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "query_lab_reservations",
            "description": "查询某个实验室某一天的预约占用情况，判断某个时段能不能约。参数日期格式 YYYY-MM-DD，时间格式 HH:MM。",
            "parameters": {
                "type": "object",
                "properties": {
                    "lab_name": {"type": "string", "description": "实验室名称"},
                    "date": {"type": "string", "description": "日期，格式 YYYY-MM-DD"},
                    "start_time": {"type": "string", "description": "想约的开始时间，格式 HH:MM，可省略"},
                    "end_time": {"type": "string", "description": "想约的结束时间，格式 HH:MM，可省略"},
                },
                "required": ["lab_name", "date"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "query_my_reservations",
            "description": "查询当前登录用户自己的预约记录，含实验室、日期、时段、状态。用户问“我的预约”“我约了什么”时用。",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]


def _json(data) -> str:
    return json.dumps(data, ensure_ascii=False)


def find_labs(db: Session, name: str) -> list[Lab]:
    """按名称找实验室，返回所有匹配项

    先精确匹配；没有精确的就模糊匹配（可能是多个，交给调用方决定是报"有多个"还是取第一个）。
    """
    if not name:
        return []
    exact = db.query(Lab).filter(Lab.name == name).all()
    if exact:
        return exact
    return db.query(Lab).filter(Lab.name.like(f"%{name}%")).order_by(Lab.id).limit(10).all()


def _find_lab(db: Session, name: str) -> Lab | None:
    """按名称找唯一实验室：模糊匹配到多个时返回 None，避免瞎猜"""
    labs = find_labs(db, name)
    return labs[0] if len(labs) == 1 else None


def _resolve_lab(db: Session, name: str):
    """返回 (实验室, 错误字典)：找不到 / 匹配到多个都算错误，让模型回去问用户"""
    labs = find_labs(db, name)
    if not labs:
        return None, {"结果": f"没有找到名为「{name}」的实验室"}
    if len(labs) > 1:
        return None, {
            "结果": "匹配到多个实验室，不能确定是哪一个",
            "候选": [lab.name for lab in labs],
            "提示": "请让用户从候选里选一个再继续",
        }
    return labs[0], None


def query_labs(db: Session, keyword: str | None = None):
    query = db.query(Lab)
    if keyword:
        query = query.filter(Lab.name.like(f"%{keyword}%"))
    labs = query.order_by(Lab.id).all()
    if not labs:
        return {"结果": "没有找到符合条件的实验室", "提示": "可以让用户去「实验室列表」页查看"}
    return {
        "实验室": [
            {
                "编号": lab.id,
                "名称": lab.name,
                "位置": lab.location,
                "容纳人数": lab.capacity,
                "开放时间": f"{lab.open_time}-{lab.close_time}"
                if lab.open_time and lab.close_time
                else "未设置",
                "状态": "开放" if lab.status == 1 else "关闭",
            }
            for lab in labs
        ]
    }


def query_lab_devices(db: Session, lab_name: str):
    lab, error = _resolve_lab(db, lab_name)
    if error:
        return error
    # 只把状态正常的设备给模型，维修中的说了也约不了，反而让回答变长
    devices = (
        db.query(Equipment)
        .filter(Equipment.lab_id == lab.id, Equipment.status == 1)
        .order_by(Equipment.id)
        .all()
    )
    if not devices:
        return {"实验室": lab.name, "结果": "该实验室暂无可预约设备（可能都处于维修状态）"}
    return {
        "实验室": lab.name,
        "设备总数": len(devices),  # 过滤后的条数，不是表里的总条数
        "设备": [
            {
                "名称": d.name,
                "型号": d.spec,
                "数量": d.quantity,
                "状态": "正常",
            }
            for d in devices
        ],
    }


def query_lab_reservations(
    db: Session,
    lab_name: str,
    date_str: str,
    start_time: str | None = None,
    end_time: str | None = None,
):
    lab, error = _resolve_lab(db, lab_name)
    if error:
        return error

    # 查询前先刷新过期状态，避免把过期预约当成占用
    reservation_service._auto_finish_expired(db)

    items = (
        db.query(Reservation)
        .filter(
            Reservation.lab_id == lab.id,
            Reservation.date == date_str,
            Reservation.status.in_([0, 1]),
        )
        .order_by(Reservation.start_time)
        .all()
    )

    occupied = []
    for r in items:
        occupied.append(
            {
                "时段": f"{r.start_time}-{r.end_time}",
                "类型": "设备" if r.equipment_id else "实验室",
                "设备": r.equipment.name if r.equipment else None,
                "状态": STATUS_TEXT.get(r.status, str(r.status)),
            }
        )

    result = {"实验室": lab.name, "日期": date_str, "已有预约": occupied or "当天暂无预约"}
    notes = []

    # 课表占用也一并向模型说明，避免它把有课的时间段当成空闲
    courses = course_service.get_courses_on_date(db, lab.id, date_str)
    if courses:
        period_times = course_service.get_period_times(db)
        result["课表占用"] = [
            {
                "时段": (
                    f"{period_times[c.period][0]}-{period_times[c.period][1]}"
                    if c.period in period_times
                    else f"第{c.period}节"
                ),
                "课程": c.course_name,
                "老师": c.teacher,
            }
            for c in courses
        ]
        notes.append("按课表，这些时段该实验室有课，不能预约")

    # 用户给了具体时段，就判断整间实验室这个时段能不能约
    if start_time and end_time:
        blocked = [
            r
            for r in items
            if r.equipment_id is None
            and r.start_time < end_time
            and r.end_time > start_time
        ]
        course_hits = course_service.get_conflicts(db, lab.id, date_str, start_time, end_time)
        result["查询时段"] = f"{start_time}-{end_time}"
        if blocked:
            result["该时段结论"] = "整间实验室已被占用，不能预约"
        elif course_hits:
            hit = course_hits[0]
            result["该时段结论"] = f"该时段有课（{hit.course_name}），不能预约"
        else:
            result["该时段结论"] = "整间实验室这个时段没有被占用，可以提交预约（仍需管理员审核）"
        result["说明"] = "；".join(notes + ["预约某个具体设备时，还要看该设备自身是否被占用"])
    elif notes:
        result["说明"] = "；".join(notes)
    return result


def find_available_labs(
    db: Session,
    date_text: str,
    start_time: str,
    end_time: str,
    people_count: int = 1,
    equipment_name: str = "",
):
    """查询某天某时段所有可预约的实验室，按容量/假期/课表/已有预约过滤"""
    try:
        datetime.strptime(date_text, "%Y-%m-%d")
    except Exception:
        return {"错误": "日期格式不对，应该是 YYYY-MM-DD，比如 2026-12-10"}
    try:
        start = datetime.strptime(start_time, "%H:%M").strftime("%H:%M")
        end = datetime.strptime(end_time, "%H:%M").strftime("%H:%M")
    except Exception:
        return {"错误": "时间格式不对，应该是 HH:MM，比如 14:00"}
    if start >= end:
        return {"错误": "结束时间必须晚于开始时间"}

    people_count = people_count or 1
    if people_count < 1:
        return {"错误": "预约人数至少为 1 人"}

    today = date.today().isoformat()
    now_time = datetime.now().strftime("%H:%M")
    if date_text < today:
        return {"错误": "不能预约已过期的日期"}
    if date_text == today and end <= now_time:
        return {"错误": "不能预约已过期的时间段"}

    holiday = (
        db.query(Holiday)
        .filter(Holiday.start_date <= date_text, Holiday.end_date >= date_text)
        .first()
    )
    if holiday:
        return {
            "日期": date_text,
            "结论": f"当天是「{holiday.name}」放假期间，所有实验室都不能预约",
            "可约实验室": [],
        }

    labs = db.query(Lab).filter(Lab.status == 1).order_by(Lab.id).all()
    available = []
    for lab in labs:
        if lab.capacity and people_count > lab.capacity:
            continue
        if lab.open_time and start < lab.open_time:
            continue
        if lab.close_time and end > lab.close_time:
            continue
        if course_service.get_conflicts(db, lab.id, date_text, start, end):
            continue

        equipment_id = None
        if equipment_name:
            matches = (
                db.query(Equipment)
                .filter(
                    Equipment.lab_id == lab.id,
                    Equipment.name.like(f"%{equipment_name}%"),
                    Equipment.status == 1,
                )
                .all()
            )
            if not matches:
                continue
            if len(matches) > 1:
                # 名称不唯一时也列出来，让模型回去问用户具体哪台
                available.append(
                    {
                        "lab_id": lab.id,
                        "实验室": lab.name,
                        "位置": lab.location,
                        "容量": lab.capacity,
                        "设备候选": [e.name for e in matches],
                        "提示": "该实验室有多台设备匹配，需要让用户选具体设备",
                    }
                )
                continue
            equipment_id = matches[0].id

        conflict = (
            db.query(Reservation)
            .filter(
                Reservation.lab_id == lab.id,
                Reservation.date == date_text,
                Reservation.status.in_([0, 1]),
                Reservation.start_time < end,
                Reservation.end_time > start,
            )
        )
        if equipment_id:
            conflict = conflict.filter(
                (Reservation.equipment_id == equipment_id)
                | (Reservation.equipment_id.is_(None))
            )
        else:
            conflict = conflict.filter(Reservation.equipment_id.is_(None))
        if conflict.first():
            continue

        item = {
            "lab_id": lab.id,
            "实验室": lab.name,
            "位置": lab.location,
            "容量": lab.capacity,
            "开放时间": f"{lab.open_time or '未设置'}-{lab.close_time or '未设置'}",
        }
        if equipment_id:
            item["设备"] = equipment_name
        available.append(item)

        if len(available) >= 10:
            break

    return {
        "日期": date_text,
        "时段": f"{start}-{end}",
        "人数": people_count,
        "可约实验室": available,
        "总数": len(available),
        "说明": "以上实验室在该时段没有被课程、假期或已有预约占用" if available else "该时段没有符合条件的实验室",
    }


def query_my_reservations(db: Session, user_id: int, user_name: str):
    """查某个用户的预约（只认 id/name，不依赖 ORM 对象，方便在工具里用独立 Session 调）"""
    reservation_service._auto_finish_expired(db)
    items = (
        db.query(Reservation)
        .filter(Reservation.user_id == user_id)
        .order_by(Reservation.id.desc())
        .limit(10)
        .all()
    )
    if not items:
        return {"结果": "当前用户还没有预约记录"}
    return {
        "用户": user_name,
        "预约": [
            {
                "实验室": r.lab.name if r.lab else None,
                "类型": "设备" if r.equipment_id else "实验室",
                "设备": r.equipment.name if r.equipment else None,
                "日期": r.date,
                "时段": f"{r.start_time}-{r.end_time}",
                "状态": STATUS_TEXT.get(r.status, str(r.status)),
            }
            for r in items
        ],
    }


def run_tool(db: Session, current_user: User, name: str, arguments: str) -> str:
    """执行一个工具调用，返回 JSON 字符串（出错也返回 JSON，让模型自己解释）"""
    try:
        args = json.loads(arguments) if arguments else {}
    except json.JSONDecodeError:
        return _json({"错误": "工具参数不是合法 JSON"})

    try:
        if name == "query_labs":
            data = query_labs(db, args.get("keyword"))
        elif name == "query_lab_devices":
            data = query_lab_devices(db, args.get("lab_name", ""))
        elif name == "query_lab_reservations":
            data = query_lab_reservations(
                db,
                args.get("lab_name", ""),
                args.get("date") or date.today().isoformat(),
                args.get("start_time"),
                args.get("end_time"),
            )
        elif name == "query_my_reservations":
            data = query_my_reservations(db, current_user.id, current_user.name)
        else:
            data = {"错误": f"未知工具 {name}"}
    except Exception as exc:  # 工具内部异常不能把整个对话打挂
        data = {"错误": f"查询失败：{exc}"}
    return _json(data)
