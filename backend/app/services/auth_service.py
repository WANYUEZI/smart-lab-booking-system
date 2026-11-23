import re

from sqlalchemy.orm import Session

from app.schemas.auth import LoginRequest, LoginResponse, RegisterRequest
from app.schemas.user import UserResponse
from app.models.user import User
from app.utils.password import verify_password, hash_password
from app.utils.jwt import create_access_token
from app.common.exceptions import BusinessException


def login(db: Session, data: LoginRequest):
    # 根据用户账号查询数据库
    user = db.query(User).filter(User.username == data.username).first()

    # 判断账号和密码是否正确
    if not user or not verify_password(data.password, user.password):
        raise BusinessException(message="账号或密码错误")

    # 验证账号的状态
    if user.status != 1:
        raise BusinessException(message="账号被禁用")

    # 创建token
    token = create_access_token(user.id)

    return LoginResponse(token=token, user=UserResponse.model_validate(user))


def register(db: Session, data: RegisterRequest):
    # 根据用户账号查询数据库
    user = db.query(User).filter(User.username == data.username).first()
    if user:
        raise BusinessException(message="账号已存在")

    phone = (data.phone or "").strip()
    if not re.fullmatch(r"1[3-9]\d{9}", phone):
        raise BusinessException(message="请输入正确的 11 位手机号")

    # 自助注册只允许学生/教师，管理员必须由后台创建，防止注册接口提权
    role = data.role if data.role in ("student", "teacher") else "student"

    user_model = User(
        username=data.username,
        password=hash_password(data.password),
        name=data.name or data.username,
        role=role,
        phone=phone,
        email=data.email,
        status=1,
    )
    db.add(user_model)
    db.commit()
    db.refresh(user_model)
