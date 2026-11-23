import os
import time
import uuid
import shutil
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Depends, Request
from sqlalchemy.orm import Session

from app.common.response import Response
from app.common.exceptions import BusinessException
from app.config import UPLOAD_DIR, MAX_FILE_SIZE, ALLOWED_EXTENSIONS
from app.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.services import operation_log_service

router = APIRouter(prefix="/files", tags=["文件管理"])


@router.post("/upload")
def upload(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """文件上传的接口"""
    if not file.filename:
        raise BusinessException(message="文件名不能为空")

    # 原始的文件名
    orignal_name = os.path.basename(file.filename)

    # 文件后缀
    ext = Path(orignal_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise BusinessException(message=f"不支持的文件后缀: {ext}")

    # 文件大小校验
    if file.size and file.size > MAX_FILE_SIZE:
        raise BusinessException(message=f"文件不能超过 {MAX_FILE_SIZE // 1024 // 1024}MB")

    # 设置唯一的文件名称
    disk_name = f"{int(time.time() * 1000)}_{uuid.uuid4().hex[:8]}{ext}"

    # 文件存储的实际路径
    save_path = UPLOAD_DIR / disk_name

    # 流式写文件
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    operation_log_service.log(
        "file_upload",
        detail={"original_name": orignal_name, "disk_name": disk_name, "size": file.size},
        request=request,
        user=current_user,
    )

    return Response.success(
        data={
            "original_name": orignal_name,
            "disk_name": disk_name,
            "size": file.size,
            "url": f"/uploads/{disk_name}",
        }
    )
