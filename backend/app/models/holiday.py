from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Holiday(Base):
    """假期/放假时间段：区间内所有实验室不可预约（含起止日）"""

    __tablename__ = "holidays"
    __table_args__ = {"comment": "假期设置表"}

    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="假期名称")
    start_date: Mapped[str] = mapped_column(
        String(20), nullable=False, comment="开始日期 YYYY-MM-DD"
    )
    end_date: Mapped[str] = mapped_column(
        String(20), nullable=False, comment="结束日期 YYYY-MM-DD"
    )
