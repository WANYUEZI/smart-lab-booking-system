from sqlalchemy import Column, String

from app.database import Base


class SystemSetting(Base):
    """系统开关类配置，key/value 形式，避免为每个开关建表"""

    __tablename__ = "system_settings"

    key = Column(String(50), unique=True, nullable=False, index=True)
    value = Column(String(255), nullable=False, default="")
