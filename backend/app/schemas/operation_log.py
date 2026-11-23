from pydantic import BaseModel


class OperationLogResponse(BaseModel):
    id: int
    user_id: int | None = None
    username: str | None = None
    user_name: str | None = None
    action: str
    success: bool
    ip: str | None = None
    detail: str | None = None
    create_time: str


class OperationLogPageResponse(BaseModel):
    list: list[OperationLogResponse]
    total: int
