# -*- coding: utf-8 -*-
"""LangGraph Agent 用的工具集（第24节）

和 ai_tools.py 的区别：
  ai_tools.py   = 纯业务查询函数 + 第23节手写循环用的 OpenAI tools 定义（保留，没删）
  agent_tools.py = 用 @tool 把同一批业务查询包成 LangChain 工具，交给 ToolNode 执行

为什么不是把 db / current_user 直接闭包进去：
  ToolNode 会并发执行模型一次吐出的多个工具调用，SQLAlchemy 的 Session 不是线程安全的，
  同一个 Session 被两个线程同时用会报 "Session is already flushing" 之类的错。
  所以闭包里只放 user_id / user_name，每个工具执行时自己开一个短 Session。
"""

import json
import re

from langchain_core.tools import tool

from app.database import SessionLocal
from app.models.equipment import Equipment
from app.models.user import User
from app.services import ai_conversation_service, ai_tools

# 允许的时间格式：14:00 / 14：00 / 9:0 → 统一成 HH:MM
_TIME_RE = re.compile(r"^(\d{1,2})[:：](\d{1,2})$")


def _norm_time(value: str) -> str | None:
    """把模型给的时间统一成 HH:MM，格式不对返回 None"""
    if not value:
        return None
    match = _TIME_RE.match(value.strip())
    if not match:
        return None
    hour, minute = int(match.group(1)), int(match.group(2))
    if hour > 23 or minute > 59:
        return None
    return f"{hour:02d}:{minute:02d}"


def _trim(data):
    """工具结果裁剪：列表最多 20 条，避免长列表把上下文撑爆"""
    if isinstance(data, list):
        return [_trim(item) for item in data[:20]]
    if isinstance(data, dict):
        return {key: _trim(value) for key, value in data.items()}
    return data


def _dump(data) -> str:
    return json.dumps(_trim(data), ensure_ascii=False)


def build_tools(user_id: int, user_name: str, conversation_id: int | None = None):
    """按当前登录用户生成一套工具，交给 ToolNode 用"""

    @tool("query_labs")
    def query_labs(keyword: str = "") -> str:
        """查询实验室列表，可看名称、位置、容纳人数、开放时间、是否开放。用户问有哪些实验室、某实验室在哪、几点开门时用。keyword 为名称关键词，如“计算机”“化学”，留空表示查全部。"""
        try:
            with SessionLocal() as db:
                labs = ai_tools.query_labs(db, keyword or None)
                # 实验室一多，回答会被撑得很长，最多给 20 条
                if isinstance(labs.get("实验室"), list) and len(labs["实验室"]) > 20:
                    labs["实验室"] = labs["实验室"][:20]
                    labs["提示"] = "实验室较多，这里只列出前 20 个，可以让用户用关键词缩小范围"
                return _dump(labs)
        except Exception as exc:
            return _dump({"错误": f"查询实验室失败：{exc}"})

    @tool("query_lab_devices")
    def query_lab_devices(lab_name: str) -> str:
        """查询某个实验室里有哪些设备，含名称、型号、数量、是否可用。用户问某实验室有什么设备时用。lab_name 为实验室名称，如“计算机实验室”。"""
        try:
            with SessionLocal() as db:
                return _dump(ai_tools.query_lab_devices(db, lab_name))
        except Exception as exc:
            return _dump({"错误": f"查询设备失败：{exc}"})

    @tool("query_lab_reservations")
    def query_lab_reservations(
        lab_name: str,
        date: str,
        start_time: str = "",
        end_time: str = "",
    ) -> str:
        """查询某个实验室某一天的预约占用情况，判断某个时段能不能约。参数日期格式 YYYY-MM-DD，时间格式 HH:MM，start_time / end_time 可省略。"""
        try:
            with SessionLocal() as db:
                return _dump(
                    ai_tools.query_lab_reservations(
                        db,
                        lab_name,
                        date,
                        start_time or None,
                        end_time or None,
                    )
                )
        except Exception as exc:
            return _dump({"错误": f"查询预约占用失败：{exc}"})

    @tool("query_my_reservations")
    def query_my_reservations() -> str:
        """查询当前登录用户自己的预约记录，含实验室、日期、时段、状态。用户问“我的预约”“我约了什么”时用。"""
        try:
            with SessionLocal() as db:
                return _dump(ai_tools.query_my_reservations(db, user_id, user_name))
        except Exception as exc:
            return _dump({"错误": f"查询我的预约失败：{exc}"})

    @tool("find_available_labs")
    def find_available_labs(
        date: str,
        start_time: str,
        end_time: str,
        people_count: int = 1,
        equipment_name: str = "",
    ) -> str:
        """查询某一天某个时段所有可预约的实验室，会同时考虑容量、开放时间、假期、课表和已有预约。用户问“明天下午哪里能约”“有没有能容纳 20 人的实验室”时用。date 格式 YYYY-MM-DD，start_time / end_time 格式 HH:MM，people_count 人数，equipment_name 可空。"""
        try:
            with SessionLocal() as db:
                return _dump(
                    ai_tools.find_available_labs(
                        db,
                        date,
                        start_time,
                        end_time,
                        people_count,
                        equipment_name or "",
                    )
                )
        except Exception as exc:
            return _dump({"错误": f"查询可约实验室失败：{exc}"})

    @tool("create_reservation")
    def create_reservation(
        lab_name: str,
        date: str,
        start_time: str,
        end_time: str,
        people_count: int = 1,
        equipment_name: str = "",
        remark: str = "",
    ) -> str:
        """为当前用户生成一条“待确认预约”，不会直接写库：前端会显示确认卡片，用户点击“确认提交预约”后才真正提交并进入待审核。参数：lab_name 实验室名称；date 日期 YYYY-MM-DD；start_time / end_time 格式 HH:MM；people_count 使用人数，默认 1；equipment_name 可空，填了就约该设备，不填就约整间实验室；remark 备注可空。只有在实验室、日期、时段都明确后才调用。"""
        try:
            time_start = _norm_time(start_time)
            time_end = _norm_time(end_time)
            if not time_start or not time_end:
                return _dump({"错误": "时间格式不对，应该是 HH:MM，比如 14:00"})
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", (date or "").strip()):
                return _dump({"错误": "日期格式不对，应该是 YYYY-MM-DD，比如 2026-11-22"})

            with SessionLocal() as db:
                lab, lab_error = ai_tools._resolve_lab(db, lab_name)
                if lab_error:
                    return _dump(lab_error)

                equipment_id = None
                if equipment_name:
                    matches = (
                        db.query(Equipment)
                        .filter(
                            Equipment.lab_id == lab.id,
                            Equipment.name.like(f"%{equipment_name}%"),
                        )
                        .all()
                    )
                    if not matches:
                        return _dump(
                            {"错误": f"「{lab.name}」里没有名为「{equipment_name}」的设备"}
                        )
                    if len(matches) > 1:
                        return _dump(
                            {
                                "错误": f"「{lab.name}」里有多个设备匹配「{equipment_name}」，不能确定是哪一个",
                                "候选": [e.name for e in matches],
                                "提示": "请让用户从候选里选一个再继续",
                            }
                        )
                    equipment_id = matches[0].id

                user = db.get(User, user_id)
                if not user:
                    return _dump({"错误": "当前用户信息异常，请重新登录后再试"})

                count = people_count or 1
                if count < 1:
                    return _dump({"错误": "预约人数至少为 1 人"})
                if lab.capacity and count > lab.capacity:
                    return _dump(
                        {"错误": f"预约人数不能超过「{lab.name}」容量 {lab.capacity} 人"}
                    )

                result = ai_conversation_service.create_pending_reservation(
                    db,
                    user,
                    {
                        "lab_id": lab.id,
                        "equipment_id": equipment_id,
                        "equipment_name": equipment_name or None,
                        "date": date.strip(),
                        "start_time": time_start,
                        "end_time": time_end,
                        "people_count": count,
                        "remark": remark or None,
                    },
                    conversation_id=conversation_id,
                )
                return _dump(result)
        except Exception as exc:
            return _dump({"错误": f"生成预约确认失败：{exc}"})

    return [
        query_labs,
        query_lab_devices,
        query_lab_reservations,
        find_available_labs,
        query_my_reservations,
        create_reservation,
    ]
