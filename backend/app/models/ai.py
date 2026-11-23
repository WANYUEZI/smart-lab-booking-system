# -*- coding: utf-8 -*-
"""AI 会话、消息、待确认操作、反馈"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class AiConversation(Base):
    __tablename__ = "ai_conversations"
    __table_args__ = {"comment": "AI 会话"}

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), comment="所属用户", nullable=False)
    title: Mapped[str] = mapped_column(String(100), comment="会话标题", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, onupdate=datetime.now, comment="最后更新时间"
    )

    messages: Mapped[list["AiMessage"]] = relationship(
        back_populates="conversation", cascade="all, delete-orphan"
    )


class AiMessage(Base):
    __tablename__ = "ai_messages"
    __table_args__ = {"comment": "AI 会话消息"}

    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("ai_conversations.id"), comment="会话", nullable=False
    )
    role: Mapped[str] = mapped_column(String(20), comment="user / assistant", nullable=False)
    content: Mapped[str] = mapped_column(Text, comment="消息正文", nullable=False, default="")
    meta: Mapped[str | None] = mapped_column(Text, comment="附加信息 JSON：sources/steps/action")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, comment="创建时间")

    conversation: Mapped[AiConversation] = relationship(back_populates="messages")


class AiPendingAction(Base):
    __tablename__ = "ai_pending_actions"
    __table_args__ = {"comment": "AI 待确认操作"}

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), comment="发起用户", nullable=False)
    conversation_id: Mapped[int | None] = mapped_column(
        ForeignKey("ai_conversations.id"), comment="所属会话"
    )
    action_type: Mapped[str] = mapped_column(String(50), comment="操作类型", nullable=False)
    payload: Mapped[str] = mapped_column(Text, comment="操作参数 JSON", nullable=False)
    summary: Mapped[str] = mapped_column(String(255), comment="给用户看的摘要", nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), comment="pending/confirmed/cancelled/expired/failed", default="pending"
    )
    result: Mapped[str | None] = mapped_column(Text, comment="执行结果 JSON")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, comment="创建时间")
    expires_at: Mapped[datetime] = mapped_column(DateTime, comment="过期时间", nullable=False)


class AiFeedback(Base):
    __tablename__ = "ai_feedback"
    __table_args__ = {"comment": "AI 回答反馈"}

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), comment="用户", nullable=False)
    conversation_id: Mapped[int | None] = mapped_column(Integer, comment="会话")
    message_id: Mapped[int | None] = mapped_column(Integer, comment="消息")
    rating: Mapped[int] = mapped_column(Integer, comment="1 有用 / -1 没用", nullable=False)
    comment: Mapped[str | None] = mapped_column(String(255), comment="备注")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, comment="创建时间")
