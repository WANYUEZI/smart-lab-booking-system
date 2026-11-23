from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.schemas.auth import LoginRequest, RegisterRequest
from app.database import get_db
from app.common.exceptions import BusinessException
from app.common.response import Response
from app.services import auth_service, operation_log_service, settings_service

router = APIRouter(prefix="/auth", tags=["权限验证"])


@router.post("/login")
def login(data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    try:
        result = auth_service.login(db, data)
    except BusinessException as e:
        operation_log_service.log(
            "auth_login",
            success=False,
            detail={"username": data.username, "reason": e.message},
            request=request,
            username=data.username,
        )
        raise
    operation_log_service.log(
        "auth_login",
        detail={"username": data.username},
        request=request,
        user=result.user,
    )
    return Response.success(data=result)


@router.post("/register")
def register(data: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    try:
        if not settings_service.is_registration_enabled(db):
            raise BusinessException(message="系统已关闭自助注册，请联系管理员开通账号")
        auth_service.register(db, data)
    except BusinessException as e:
        operation_log_service.log(
            "auth_register",
            success=False,
            detail={"username": data.username, "reason": e.message},
            request=request,
            username=data.username,
        )
        raise
    operation_log_service.log(
        "auth_register",
        detail={"username": data.username, "name": data.name, "role": data.role},
        request=request,
        username=data.username,
        user_name=data.name,
    )
    return Response.success(message="注册成功")
