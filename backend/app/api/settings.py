from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_admin
from app.models.user import User
from app.services import operation_log_service, settings_service

router = APIRouter(prefix="/settings", tags=["系统设置"])


class RegistrationSettingRequest(BaseModel):
    enabled: bool


@router.get("/public")
def get_public_settings(db: Session = Depends(get_db)):
    """登录页/注册页读取公开开关（无需登录）"""
    return Response.success(
        data={"registration_enabled": settings_service.is_registration_enabled(db)}
    )


@router.put("/registration")
def update_registration(
    data: RegistrationSettingRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """开关自助注册（仅管理员）"""
    enabled = settings_service.set_registration_enabled(db, data.enabled)
    operation_log_service.log(
        "setting_registration_update",
        detail={"enabled": enabled},
        request=request,
        user=current_user,
    )
    return Response.success(
        data={"registration_enabled": enabled},
        message="已开启自助注册" if enabled else "已关闭自助注册",
    )
