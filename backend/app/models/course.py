from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.lab import Lab


class CourseSchedule(Base):
    """课表占用：某实验室在某段日期内，每周几的第几节被课程占用"""

    __tablename__ = "course_schedules"
    __table_args__ = {"comment": "课表导入/录入的课程占用表"}

    lab_id: Mapped[int] = mapped_column(
        ForeignKey("labs.id"), nullable=False, index=True, comment="实验室"
    )
    weekday: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="星期几 1-7（周一=1，周日=7）"
    )
    period: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="节次 1-6（对应 course_service.PERIOD_TIMES）"
    )
    start_date: Mapped[str] = mapped_column(
        String(20), nullable=False, comment="生效开始日期 YYYY-MM-DD"
    )
    end_date: Mapped[str] = mapped_column(
        String(20), nullable=False, comment="生效结束日期 YYYY-MM-DD"
    )
    course_name: Mapped[str] = mapped_column(String(120), nullable=False, comment="课程名称")
    teacher: Mapped[str | None] = mapped_column(String(100), nullable=True, comment="任课老师")
    source: Mapped[str] = mapped_column(
        String(20), default="import", comment="来源：import 导入 / manual 录入"
    )

    lab: Mapped[Lab] = relationship()
