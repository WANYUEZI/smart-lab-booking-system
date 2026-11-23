import json
import logging
from datetime import date, datetime, time, timedelta

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.operation_log import OperationLog

logger = logging.getLogger(__name__)


def client_ip(request) -> str | None:
    """优先取反向代理转发的真实 IP，其次取直连 IP"""
    if request is None:
        return None
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()[:64]
    return request.client.host if request.client else None


def log(
    action: str,
    *,
    success: bool = True,
    detail: dict | str | None = None,
    request=None,
    user=None,
    user_id: int | None = None,
    username: str | None = None,
    user_name: str | None = None,
):
    """写一条操作日志。

    用独立的 Session，不掺进业务事务：
    业务失败回滚/抛异常时日志照样能落库，也不会因为日志把业务提交搞脏。
    """
    try:
        if user is not None:
            user_id = getattr(user, "id", user_id)
            username = getattr(user, "username", username)
            user_name = getattr(user, "name", user_name) or user_name

        if detail is not None and not isinstance(detail, str):
            detail = json.dumps(detail, ensure_ascii=False, default=str)

        with SessionLocal() as db:
            db.add(
                OperationLog(
                    user_id=user_id,
                    username=username,
                    user_name=user_name,
                    action=action,
                    success=success,
                    ip=client_ip(request),
                    detail=detail,
                )
            )
            db.commit()
    except Exception:
        # 日志失败不能影响主流程
        logger.exception("写操作日志失败 action=%s", action)


def get_log_page(
    db: Session,
    page: int = 1,
    page_size: int = 10,
    action: str = "",
    user_keyword: str = "",
    success: bool | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
):
    query = db.query(OperationLog)

    if action:
        query = query.filter(OperationLog.action.like(f"%{action.strip()}%"))
    if user_keyword:
        kw = f"%{user_keyword.strip()}%"
        query = query.filter(
            or_(
                OperationLog.username.like(kw),
                OperationLog.user_name.like(kw),
            )
        )
    if success is not None:
        query = query.filter(OperationLog.success == success)
    if start_date:
        query = query.filter(OperationLog.create_time >= datetime.combine(start_date, time.min))
    if end_date:
        query = query.filter(OperationLog.create_time <= datetime.combine(end_date, time.max))

    total = query.count()
    rows = (
        query.order_by(OperationLog.create_time.desc(), OperationLog.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {"list": rows, "total": total}


def get_stats(db: Session):
    """首页/日志页顶部用的小统计：今日与近 7 天的操作量、失败量、活跃账号"""
    now = datetime.now()
    today_start = datetime.combine(date.today(), time.min)
    week_start = now - timedelta(days=7)

    base = db.query(OperationLog)

    today_total = base.filter(OperationLog.create_time >= today_start).count()
    today_failed = base.filter(
        OperationLog.create_time >= today_start, OperationLog.success.is_(False)
    ).count()
    week_total = base.filter(OperationLog.create_time >= week_start).count()
    week_failed = base.filter(
        OperationLog.create_time >= week_start, OperationLog.success.is_(False)
    ).count()
    week_users = (
        base.filter(
            OperationLog.create_time >= week_start,
            OperationLog.username.isnot(None),
        )
        .with_entities(func.count(func.distinct(OperationLog.username)))
        .scalar()
        or 0
    )

    return {
        "today_total": today_total,
        "today_failed": today_failed,
        "week_total": week_total,
        "week_failed": week_failed,
        "week_users": week_users,
    }
