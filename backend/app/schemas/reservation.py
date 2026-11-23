from pydantic import BaseModel, ConfigDict


class ReservationCreateRequest(BaseModel):
    lab_id: int
    equipment_id: int | None = None  # 空表示只预约实验室
    date: str
    start_time: str
    end_time: str
    people_count: int | None = 1
    remark: str | None = None


class ReservationAuditRequest(BaseModel):
    status: int  # 1通过 2拒绝
    access_password: str | None = None  # 审核通过时可填写门禁密码


class ReservationResponse(BaseModel):
    id: int
    user_id: int
    user_name: str | None = None
    user_phone: str | None = None
    lab_id: int
    lab_name: str | None = None
    equipment_id: int | None = None
    equipment_name: str | None = None
    type: str | None = None  # 设备 / 实验室
    date: str
    start_time: str
    end_time: str
    people_count: int | None = 1
    remark: str | None = None
    access_password: str | None = None
    status: int

    model_config = ConfigDict(from_attributes=True)


class ReservationPageResponse(BaseModel):
    list: list[ReservationResponse]
    total: int
