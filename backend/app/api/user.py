import csv
import io
from datetime import date
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.models.user import User
from app.database import get_db
from app.dependencies.auth import get_current_user, get_current_admin
from app.schemas.user import (
    UserResponse,
    UserUpdateRequest,
    UserCreateRequest,
    ChangePasswordRequest,
    UserPageResponse,
)
from app.common.exceptions import BusinessException
from app.common.response import Response
from app.services import user_service, operation_log_service

router = APIRouter(prefix="/user", tags=["用户信息"])


@router.get("/info")
def get_user_info(current_user: User = Depends(get_current_user)):
    """获取当前登录用户信息"""
    return Response.success(data=UserResponse.model_validate(current_user))


@router.put("/update")
def update_user_info(
    data: UserUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """修改当前登录用户信息"""
    user = user_service.update_user(db, current_user, data)
    operation_log_service.log(
        "user_profile_update",
        detail=data.model_dump(exclude_none=True),
        request=request,
        user=current_user,
    )
    return Response.success(data=UserResponse.model_validate(user))


@router.put("/password")
def change_user_password(
    data: ChangePasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """修改当前登录用户密码"""
    user_service.change_password(db, current_user, data)
    operation_log_service.log("user_password_change", request=request, user=current_user)
    return Response.success(message="密码修改成功")


@router.get("/list")
def get_user_list(
    page: int = 1,
    page_size: int = 10,
    keyword: str = "",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """用户列表（仅管理员可访问）"""
    result = user_service.get_user_page(db, page, page_size, keyword)
    # 序列化为 UserPageResponse，避免把 password 返回给前端
    data = {
        "list": [UserResponse.model_validate(u) for u in result["list"]],
        "total": result["total"],
    }
    return Response.success(data=UserPageResponse(**data))


@router.post("/import")
def import_users(
    request: Request,
    file: UploadFile = File(...),
    default_password: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """批量导入账号（CSV / XLSX / XLSM，仅管理员）"""
    if not file.filename:
        raise BusinessException(message="请选择文件")
    content = file.file.read()
    if not content:
        raise BusinessException(message="文件是空的")
    try:
        result = user_service.import_users(db, file.filename, content, default_password)
    except ValueError as e:
        raise BusinessException(message=str(e))
    except BusinessException:
        raise
    except Exception as e:
        raise BusinessException(message=f"解析失败：{e}")

    operation_log_service.log(
        "user_import",
        detail={
            "filename": file.filename,
            "imported": result["imported"],
            "skipped": result["skipped"],
        },
        request=request,
        user=current_user,
    )
    return Response.success(data=result, message="导入完成")


@router.get("/export")
def export_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """导出账号 CSV（仅管理员，不含密码）"""
    rows = user_service.export_users_csv(db)
    output = io.StringIO()
    csv.writer(output).writerows(rows)
    content = "\ufeff" + output.getvalue()
    filename = f"账号_{date.today().isoformat()}.csv"
    return StreamingResponse(
        iter([content]),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": (
                f"attachment; filename=\"users_{date.today().isoformat()}.csv\"; "
                f"filename*=UTF-8''{quote(filename)}"
            )
        },
    )


@router.post("")
def create_user(
    data: UserCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """新增用户（仅管理员）"""
    user = user_service.create_user(db, data)
    operation_log_service.log(
        "user_create",
        detail={"target_id": user.id, "username": user.username, "name": user.name, "role": user.role},
        request=request,
        user=current_user,
    )
    return Response.success(data=UserResponse.model_validate(user), message="新增成功")


@router.put("/{user_id}")
def update_user(
    user_id: int,
    data: UserUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """修改用户（仅管理员）"""
    user = user_service.update_user_by_admin(db, user_id, data)
    operation_log_service.log(
        "user_update",
        detail={"target_id": user_id, "fields": data.model_dump(exclude_none=True)},
        request=request,
        user=current_user,
    )
    return Response.success(data=UserResponse.model_validate(user), message="修改成功")


@router.delete("/{user_id}")
def delete_user(
    user_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """删除用户（仅管理员）"""
    user_service.delete_user(db, user_id)
    operation_log_service.log(
        "user_delete",
        detail={"target_id": user_id},
        request=request,
        user=current_user,
    )
    return Response.success(message="删除成功")

