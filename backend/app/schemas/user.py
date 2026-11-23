from pydantic import BaseModel, ConfigDict


class UserResponse(BaseModel):
    id: int
    username: str
    name: str
    role: str
    email: str | None = None
    phone: str | None = None
    avatar: str | None = None
    status: int

    model_config = ConfigDict(from_attributes=True)


class UserUpdateRequest(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    avatar: str | None = None
    # 管理员可改的字段
    role: str | None = None
    status: int | None = None


class UserCreateRequest(BaseModel):
    username: str
    password: str
    name: str | None = None
    role: str = "student"
    email: str | None = None
    phone: str | None = None
    avatar: str | None = None


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str


class UserPageResponse(BaseModel):
    list: list[UserResponse]
    total: int
