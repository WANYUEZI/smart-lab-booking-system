import csv
import io
from datetime import date
from urllib.parse import quote

from fastapi import APIRouter, Depends, Request, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_admin
from app.models.user import User
from app.schemas.course import (
    CourseCreateRequest,
    CourseImportResult,
    CoursePageResponse,
    CourseResponse,
    PeriodTimeUpdateRequest,
)
from app.services import course_service, operation_log_service

router = APIRouter(prefix="/course", tags=["课表导入"])


def _to_response(row, period_times: dict) -> CourseResponse:
    rng = period_times.get(row.period)
    return CourseResponse(
        id=row.id,
        lab_id=row.lab_id,
        lab_name=row.lab.name if row.lab else None,
        weekday=row.weekday,
        period=row.period,
        time_range=f"{rng[0]}-{rng[1]}" if rng else None,
        start_date=row.start_date,
        end_date=row.end_date,
        course_name=row.course_name,
        teacher=row.teacher,
        source=row.source,
    )


@router.get("/periods")
def get_periods(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """节次时间配置（仅管理员）"""
    times = course_service.get_period_times(db)
    data = [
        {"period": p, "start_time": rng[0], "end_time": rng[1]}
        for p, rng in sorted(times.items())
    ]
    return Response.success(data=data)


@router.put("/periods")
def update_periods(
    data: PeriodTimeUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """保存节次时间（仅管理员，整体 1-6 节，校验不重叠）"""
    times = course_service.update_period_times(db, data.items)
    operation_log_service.log(
        "course_period_update",
        detail={"items": [{"period": p, "start_time": r[0], "end_time": r[1]} for p, r in times.items()]},
        request=request,
        user=current_user,
    )
    return Response.success(message="节次时间已保存")


@router.get("/list")
def get_course_list(
    page: int = 1,
    page_size: int = 25,
    lab_id: int | None = None,
    weekday: int | None = None,
    period: int | None = None,
    keyword: str = "",
    teacher: str = "",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """课表分页（仅管理员）"""
    result = course_service.get_course_page(
        db, page, page_size, lab_id, weekday, period, keyword, teacher
    )
    period_times = course_service.get_period_times(db)
    data = {
        "list": [_to_response(r, period_times) for r in result["list"]],
        "total": result["total"],
    }
    return Response.success(data=CoursePageResponse(**data))


@router.post("/import")
def import_course(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """导入课表（CSV / XLSX / XLSM，仅管理员）"""
    if not file.filename:
        raise BusinessException(message="请选择文件")
    content = file.file.read()
    if not content:
        raise BusinessException(message="文件是空的")

    try:
        result = course_service.import_file(db, file.filename, content)
    except BusinessException:
        raise
    except ValueError as e:
        raise BusinessException(message=str(e))
    except Exception as e:
        raise BusinessException(message=f"解析失败：{e}")

    operation_log_service.log(
        "course_import",
        detail={
            "filename": file.filename,
            "imported": result["imported"],
            "updated": result["updated"],
            "skipped": result["skipped"],
        },
        request=request,
        user=current_user,
    )
    return Response.success(data=CourseImportResult(**result), message="导入完成")


@router.post("")
def create_course(
    data: CourseCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """手动录入课表（仅管理员）"""
    try:
        result = course_service.create_manual(db, data)
    except ValueError as e:
        raise BusinessException(message=str(e))

    operation_log_service.log(
        "course_create",
        detail={
            "lab_ids": data.lab_ids,
            "weekday": data.weekday,
            "periods": data.periods,
            "start_date": data.start_date,
            "end_date": data.end_date,
            "course_name": data.course_name,
            "teacher": data.teacher,
            **result,
        },
        request=request,
        user=current_user,
    )
    return Response.success(
        data=result,
        message=f"录入完成：新增 {result['created']} 条，更新 {result['updated']} 条",
    )


@router.get("/export")
def export_course(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """导出课表 CSV（带 BOM，Excel 直接打开不乱码）"""
    rows = course_service.export_rows(db)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerows(rows)
    content = "\ufeff" + output.getvalue()
    filename = f"课表_{date.today().isoformat()}.csv"
    # 响应头只能放 latin-1，中文文件名用 RFC 5987 的 filename* 传，给个 ASCII 兜底名
    return StreamingResponse(
        iter([content]),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": (
                f"attachment; filename=\"course_{date.today().isoformat()}.csv\"; "
                f"filename*=UTF-8''{quote(filename)}"
            )
        },
    )


@router.delete("/all")
def clear_all_course(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """清空全部课表占用（仅管理员）"""
    deleted = course_service.clear_all(db)
    operation_log_service.log(
        "course_clear_all",
        detail={"deleted": deleted},
        request=request,
        user=current_user,
    )
    return Response.success(message=f"已清空 {deleted} 条课表占用")


@router.delete("/lab/{lab_id}")
def clear_lab_course(
    lab_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """清空某个实验室的课表占用（仅管理员）"""
    deleted = course_service.clear_by_lab(db, lab_id)
    operation_log_service.log(
        "course_clear_lab",
        detail={"lab_id": lab_id, "deleted": deleted},
        request=request,
        user=current_user,
    )
    return Response.success(message=f"已清空该实验室 {deleted} 条课表占用")


@router.delete("/{course_id}")
def delete_course(
    course_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """删除单条课表（仅管理员）"""
    course_service.delete_course(db, course_id)
    operation_log_service.log(
        "course_delete",
        detail={"course_id": course_id},
        request=request,
        user=current_user,
    )
    return Response.success(message="删除成功")
