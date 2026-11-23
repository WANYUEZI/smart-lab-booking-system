from typing import Optional

from sqlalchemy import Boolean, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class OperationLog(Base):
    """操作日志：谁在什么时候做了什么、成没成功、来源 IP、详情"""

    __tablename__ = "operation_log"

    user_id: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, index=True, comment="执行者ID"
    )
    username: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, index=True, comment="执行者账号/工号"
    )
    user_name: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="执行者姓名"
    )
    action: Mapped[str] = mapped_column(
        String(64), index=True, comment="动作标识，如 booking_create"
    )
    success: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False, comment="是否成功"
    )
    ip: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, comment="客户端IP")
    detail: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, comment="详情 JSON 字符串"
    )
