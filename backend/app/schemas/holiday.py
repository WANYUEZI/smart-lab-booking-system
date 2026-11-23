from pydantic import BaseModel, ConfigDict


class HolidayCreateRequest(BaseModel):
    name: str
    start_date: str
    end_date: str


class HolidayUpdateRequest(BaseModel):
    name: str | None = None
    start_date: str | None = None
    end_date: str | None = None


class HolidayResponse(BaseModel):
    id: int
    name: str
    start_date: str
    end_date: str

    model_config = ConfigDict(from_attributes=True)


class HolidayPageResponse(BaseModel):
    list: list[HolidayResponse]
    total: int
