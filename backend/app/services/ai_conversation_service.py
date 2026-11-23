# -*- coding: utf-8 -*-
"""AI 会话持久化、待确认操作、回答反馈"""

import json
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.models.ai import AiConversation, AiFeedback, AiMessage, AiPendingAction
from app.models.lab import Lab
from app.models.user import User
from app.schemas.reservation import ReservationCreateRequest
from app.services import reservation_service

ACTION_TTL_MINUTES = 15


def _json_load(text: str | None, default=None):
    if not text:
        return default
    try:
        return json.loads(text)
    except Exception:
        return default


def list_conversations(db: Session, user_id: int, limit: int = 20):
    rows = (
        db.query(AiConversation)
        .filter(AiConversation.user_id == user_id)
        .order_by(AiConversation.updated_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": row.id,
            "title": row.title,
            "updated_at": row.updated_at.strftime("%Y-%m-%d %H:%M") if row.updated_at else None,
        }
        for row in rows
    ]


def get_conversation_messages(db: Session, user_id: int, conversation_id: int):
    conversation = (
        db.query(AiConversation)
        .filter(AiConversation.id == conversation_id, AiConversation.user_id == user_id)
        .first()
    )
    if not conversation:
        raise BusinessException(message="会话不存在")
    rows = (
        db.query(AiMessage)
        .filter(AiMessage.conversation_id == conversation_id)
        .order_by(AiMessage.id.asc())
        .all()
    )
    return [
        {
            "id": row.id,
            "role": row.role,
            "content": row.content,
            "meta": _json_load(row.meta, {}),
            "created_at": row.created_at.strftime("%Y-%m-%d %H:%M") if row.created_at else None,
        }
        for row in rows
    ]


def create_conversation(db: Session, user_id: int, title: str):
    conversation = AiConversation(user_id=user_id, title=title[:100] or "新的对话")
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


def touch_conversation(db: Session, conversation_id: int):
    conversation = db.query(AiConversation).filter(AiConversation.id == conversation_id).first()
    if conversation:
        conversation.updated_at = datetime.now()
        db.commit()


def add_message(db: Session, conversation_id: int, role: str, content: str, meta: dict | None = None):
    message = AiMessage(
        conversation_id=conversation_id,
        role=role,
        content=content or "",
        meta=json.dumps(meta or {}, ensure_ascii=False),
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def save_feedback(db: Session, user: User, data):
    rating = 1 if data.rating == 1 else -1
    feedback = AiFeedback(
        user_id=user.id,
        conversation_id=data.conversation_id,
        message_id=data.message_id,
        rating=rating,
        comment=(data.comment or "")[:255] or None,
    )
    db.add(feedback)
    db.commit()
    return feedback


def _summary(payload: dict) -> str:
    equipment = payload.get("equipment_name") or "整间实验室"
    return (
        f"{payload.get('lab_name') or '实验室'} · {payload.get('date')} "
        f"{payload.get('start_time')}-{payload.get('end_time')} · {equipment} "
        f"· {payload.get('people_count') or 1} 人"
    )


def create_pending_reservation(
    db: Session,
    user: User,
    payload: dict,
    conversation_id: int | None = None,
):
    """AI 只生成待确认操作，用户点确认后才真正写预约"""
    lab = db.query(Lab).filter(Lab.id == payload.get("lab_id")).first()
    if not lab:
        return {"错误": "实验室不存在，无法生成预约确认"}
    payload["lab_name"] = lab.name
    payload.setdefault("people_count", 1)
    action = AiPendingAction(
        user_id=user.id,
        conversation_id=conversation_id,
        action_type="create_reservation",
        payload=json.dumps(payload, ensure_ascii=False),
        summary=_summary(payload),
        status="pending",
        expires_at=datetime.now() + timedelta(minutes=ACTION_TTL_MINUTES),
    )
    db.add(action)
    db.commit()
    db.refresh(action)
    return {
        "待确认": True,
        "action_id": action.id,
        "预约信息": action.summary,
        "提示": (
            "已生成预约确认卡片，还没有提交。请让用户点击卡片上的“确认提交预约”，"
            "点击后才会真正提交并进入待审核；不要直接说预约已成功。"
        ),
    }


def _ensure_action(db: Session, user_id: int, action_id: int):
    action = db.query(AiPendingAction).filter(AiPendingAction.id == action_id).first()
    if not action:
        raise BusinessException(message="确认操作不存在或已失效")
    if action.user_id != user_id:
        raise BusinessException(message="无权操作该确认")
    if action.status != "pending":
        raise BusinessException(message="该确认已处理，不能重复提交")
    if action.expires_at < datetime.now():
        action.status = "expired"
        db.commit()
        raise BusinessException(message="确认已过期，请重新让 AI 生成预约")
    return action


def confirm_action(db: Session, user: User, action_id: int):
    action = _ensure_action(db, user.id, action_id)
    payload = _json_load(action.payload, {})
    try:
        reservation = reservation_service.create_reservation(
            db,
            user,
            ReservationCreateRequest(
                lab_id=payload.get("lab_id"),
                equipment_id=payload.get("equipment_id"),
                date=payload.get("date"),
                start_time=payload.get("start_time"),
                end_time=payload.get("end_time"),
                people_count=payload.get("people_count") or 1,
                remark=payload.get("remark"),
            ),
        )
    except BusinessException as exc:
        action.status = "failed"
        action.result = json.dumps({"错误": exc.message}, ensure_ascii=False)
        db.commit()
        raise
    action.status = "confirmed"
    action.result = json.dumps(
        {"reservation_id": reservation.id, "状态": "待审核"}, ensure_ascii=False
    )
    db.commit()
    return {
        "action_id": action.id,
        "reservation_id": reservation.id,
        "status": "confirmed",
        "summary": action.summary,
        "message": "预约已提交，等待管理员审核",
    }


def cancel_action(db: Session, user: User, action_id: int):
    action = _ensure_action(db, user.id, action_id)
    action.status = "cancelled"
    db.commit()
    return {"action_id": action.id, "status": "cancelled"}
