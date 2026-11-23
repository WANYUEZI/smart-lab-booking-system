from pydantic import BaseModel, ConfigDict


class CourseCreateRequest(BaseModel):
    """手动录入：一次可给多个实验室、多个节次"""

    lab_ids: list[int]
    weekday: int
    periods: list[int]
    start_date: str
    end_date: str
    course_name: str
    teacher: str | None = None


class CourseResponse(BaseModel):
    id: int
    lab_id: int
    lab_name: str | None = None
    weekday: int
    period: int
    time_range: str | None = None
    start_date: str
    end_date: str
    course_name: str
    teacher: str | None = None
    source: str | None = None

    model_config = ConfigDict(from_attributes=True)


class CoursePageResponse(BaseModel):
    list: list[CourseResponse]
    total: int


class CourseImportResult(BaseModel):
    imported: int
    updated: int
    skipped: int
    errors: list[str] = []


class PeriodTimeItem(BaseModel):
    period: int
    start_time: str
    end_time: str


class PeriodTimeUpdateRequest(BaseModel):
    items: list[PeriodTimeItem]
