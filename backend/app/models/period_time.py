from sqlalchemy import Column, Integer, String

from app.database import Base


class PeriodTime(Base):
    """节次对应的上下课时间（全局一份，管理员可在课表页调整）"""

    __tablename__ = "period_times"

    period = Column(Integer, unique=True, nullable=False, index=True)
    start_time = Column(String(5), nullable=False)
    end_time = Column(String(5), nullable=False)
