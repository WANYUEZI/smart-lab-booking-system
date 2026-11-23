import csv
import io
import re
from datetime import date, datetime

from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.models.course import CourseSchedule
from app.models.lab import Lab
from app.models.period_time import PeriodTime
from app.schemas.course import CourseCreateRequest

# 节次默认时间（第一次打开课表页会自动写进 period_times 表，之后以数据库为准）
DEFAULT_PERIOD_TIMES = {
    1: ("08:00", "09:40"),
    2: ("10:00", "11:40"),
    3: ("14:00", "15:40"),
    4: ("16:00", "17:40"),
    5: ("19:00", "20:40"),
    6: ("20:50", "22:30"),
}

# 兼容旧引用：只作默认值，实际时间请用 get_period_times(db)
PERIOD_TIMES = DEFAULT_PERIOD_TIMES

PERIOD_COUNT = 6

TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})$")

WEEKDAY_TEXT = {1: "周一", 2: "周二", 3: "周三", 4: "周四", 5: "周五", 6: "周六", 7: "周日"}

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

HEADER_ALIASES = {
    "lab": ["实验室", "课室", "教室", "实验室名称", "课室名称"],
    "weekday": ["星期几", "星期", "周几", "星期几(1-7)"],
    "period": ["节次", "节", "大节", "第几节"],
    "start_date": ["开始日期", "生效开始日期", "起始日期"],
    "end_date": ["结束日期", "生效结束日期", "截止日期"],
    "course_name": ["课程名称", "课程"],
    "teacher": ["任课老师", "教师", "老师", "任课教师"],
}

REQUIRED_FIELDS = ["lab", "weekday", "period", "start_date", "end_date", "course_name"]


def _normalize_time(value: str) -> str:
    text = str(value or "").strip()
    matched = TIME_RE.match(text)
    if not matched:
        raise ValueError(f"时间格式应为 HH:MM：{value}")
    hour, minute = int(matched.group(1)), int(matched.group(2))
    if hour > 23 or minute > 59:
        raise ValueError(f"时间不合法：{value}")
    return f"{hour:02d}:{minute:02d}"


def get_period_times(db: Session) -> dict[int, tuple[str, str]]:
    """读取节次时间；表为空时自动写入默认值（不改已有记录）"""
    rows = db.query(PeriodTime).order_by(PeriodTime.period).all()
    existing = {r.period for r in rows}
    missing = [p for p in DEFAULT_PERIOD_TIMES if p not in existing]
    if missing:
        for p in missing:
            start, end = DEFAULT_PERIOD_TIMES[p]
            db.add(PeriodTime(period=p, start_time=start, end_time=end))
        db.commit()
        rows = db.query(PeriodTime).order_by(PeriodTime.period).all()

    result = dict(DEFAULT_PERIOD_TIMES)
    for row in rows:
        if row.period in DEFAULT_PERIOD_TIMES:
            result[row.period] = (row.start_time, row.end_time)
    return result


def update_period_times(db: Session, items) -> dict[int, tuple[str, str]]:
    """整体保存 1-6 节时间：必须齐全、开始<结束、相邻节次不重叠"""
    if len(items) != PERIOD_COUNT:
        raise BusinessException(message=f"请填写完整的 {PERIOD_COUNT} 个节次时间")

    parsed = {}
    for item in items:
        period = int(item.period)
        if period not in DEFAULT_PERIOD_TIMES:
            raise BusinessException(message=f"节次超出范围：{period}")
        if period in parsed:
            raise BusinessException(message=f"节次重复：{period}")
        try:
            start = _normalize_time(item.start_time)
            end = _normalize_time(item.end_time)
        except ValueError as e:
            raise BusinessException(message=str(e))
        if start >= end:
            raise BusinessException(message=f"第{period}节结束时间必须晚于开始时间")
        parsed[period] = (start, end)

    if len(parsed) != PERIOD_COUNT:
        raise BusinessException(message=f"请填写完整的 {PERIOD_COUNT} 个节次时间")

    # 时间先后顺序校验：第 1 节结束不能晚于第 2 节开始，以此类推
    for period in range(1, PERIOD_COUNT):
        if parsed[period][1] > parsed[period + 1][0]:
            raise BusinessException(
                message=f"第{period}节与第{period + 1}节时间重叠，请检查上下课时间"
            )

    rows = {r.period: r for r in db.query(PeriodTime).all()}
    for period, (start, end) in parsed.items():
        row = rows.get(period)
        if row:
            row.start_time = start
            row.end_time = end
        else:
            db.add(PeriodTime(period=period, start_time=start, end_time=end))
    db.commit()
    return parsed


def period_time(period: int, period_times: dict | None = None):
    times = period_times or PERIOD_TIMES
    return times.get(period)


def period_text(period: int, period_times: dict | None = None) -> str:
    rng = period_time(period, period_times)
    return f"第{period}节 {rng[0]}-{rng[1]}" if rng else f"第{period}节"


def parse_date_value(value) -> str:
    """支持 Excel 日期单元格、2025-09-01、2025/9/1、2025.9.1"""
    if value is None:
        raise ValueError("日期为空")
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    text = str(value).strip()
    if not text:
        raise ValueError("日期为空")
    text = text.split(" ")[0].replace("/", "-").replace(".", "-")
    parts = text.split("-")
    if len(parts) != 3:
        raise ValueError(f"无法识别的日期：{value}")
    y, m, d = (int(p) for p in parts)
    return f"{y:04d}-{m:02d}-{d:02d}"


def parse_weekday_value(value) -> int:
    """周一 / 星期一 / 礼拜一 / 1 / 一 → 1..7"""
    text = str(value).strip()
    if not text:
        raise ValueError("星期为空")
    text = text.replace("星期", "").replace("礼拜", "").replace("周", "").strip()
    mapping = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "日": 7, "天": 7}
    if text in mapping:
        return mapping[text]
    if text.isdigit() and 1 <= int(text) <= 7:
        return int(text)
    raise ValueError(f"无法识别的星期：{value}")


def parse_periods_value(value) -> list[int]:
    """3 / 第3节 / 2-3 / 2,3 / 2、3 → [..]，只接受 1-6"""
    if value is None or str(value).strip() == "":
        raise ValueError("节次为空")
    text = str(value).strip()
    text = text.replace("第", "").replace("节", "").replace("大节", "")
    text = text.replace("，", ",").replace("、", ",").replace("~", "-").replace("—", "-")
    periods: list[int] = []
    for part in re.split(r"[,，]", text):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            if not a.strip().isdigit() or not b.strip().isdigit():
                raise ValueError(f"无法识别的节次：{value}")
            periods.extend(range(int(a), int(b) + 1))
        else:
            if not part.isdigit():
                raise ValueError(f"无法识别的节次：{value}")
            periods.append(int(part))
    if not periods:
        raise ValueError(f"无法识别的节次：{value}")
    for p in periods:
        if p not in DEFAULT_PERIOD_TIMES:
            raise ValueError(f"节次超出范围（只支持 1-{PERIOD_COUNT}）：{p}")
    # 去重保序
    return list(dict.fromkeys(periods))


def _validate_range(start_date: str, end_date: str):
    if end_date < start_date:
        raise ValueError("结束日期不能早于开始日期")


def resolve_lab(db: Session, token: str) -> Lab:
    """按实验室名称解析；支持带编号的模糊名（如 517 → 致用楼517）"""
    token = (token or "").strip()
    if not token:
        raise ValueError("实验室为空")

    lab = db.query(Lab).filter(Lab.name == token).first()
    if lab:
        return lab

    candidates = db.query(Lab).filter(Lab.name.like(f"%{token}%")).all()
    if len(candidates) == 1:
        return candidates[0]
    if len(candidates) > 1:
        names = "、".join(c.name for c in candidates[:5])
        raise ValueError(f"实验室「{token}」匹配到多个：{names}，请写完整名称")
    raise ValueError(f"实验室不存在：{token}")


def get_course_page(
    db: Session,
    page: int = 1,
    page_size: int = 10,
    lab_id: int | None = None,
    weekday: int | None = None,
    period: int | None = None,
    keyword: str = "",
    teacher: str = "",
):
    query = db.query(CourseSchedule)
    if lab_id:
        query = query.filter(CourseSchedule.lab_id == lab_id)
    if weekday:
        query = query.filter(CourseSchedule.weekday == weekday)
    if period:
        query = query.filter(CourseSchedule.period == period)
    if keyword:
        query = query.filter(CourseSchedule.course_name.like(f"%{keyword.strip()}%"))
    if teacher:
        query = query.filter(CourseSchedule.teacher.like(f"%{teacher.strip()}%"))

    total = query.count()
    rows = (
        query.order_by(
            CourseSchedule.start_date.desc(),
            CourseSchedule.lab_id,
            CourseSchedule.weekday,
            CourseSchedule.period,
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {"list": rows, "total": total}


def _upsert_row(
    db: Session,
    lab: Lab,
    weekday: int,
    period: int,
    start_date: str,
    end_date: str,
    course_name: str,
    teacher: str | None,
    source: str,
):
    existing = (
        db.query(CourseSchedule)
        .filter(
            CourseSchedule.lab_id == lab.id,
            CourseSchedule.weekday == weekday,
            CourseSchedule.period == period,
            CourseSchedule.start_date == start_date,
            CourseSchedule.end_date == end_date,
        )
        .first()
    )
    if existing:
        existing.course_name = course_name
        existing.teacher = teacher
        existing.source = source
        return False

    db.add(
        CourseSchedule(
            lab_id=lab.id,
            weekday=weekday,
            period=period,
            start_date=start_date,
            end_date=end_date,
            course_name=course_name,
            teacher=teacher,
            source=source,
        )
    )
    return True


def create_manual(db: Session, data: CourseCreateRequest):
    """手动录入：一个实验室 + 一个节次 = 一条记录"""
    if not data.lab_ids:
        raise BusinessException(message="请至少选择一个实验室")
    if not 1 <= data.weekday <= 7:
        raise BusinessException(message="星期必须在 1-7")
    periods = [p for p in dict.fromkeys(data.periods) if p in DEFAULT_PERIOD_TIMES]
    if not periods:
        raise BusinessException(message="请至少选择一个节次（1-6）")

    start_date = parse_date_value(data.start_date)
    end_date = parse_date_value(data.end_date)
    _validate_range(start_date, end_date)

    course_name = (data.course_name or "").strip()
    if not course_name:
        raise BusinessException(message="课程名称不能为空")
    teacher = (data.teacher or "").strip() or None

    created = 0
    updated = 0
    for lab_id in data.lab_ids:
        lab = db.query(Lab).filter(Lab.id == lab_id).first()
        if not lab:
            raise BusinessException(message=f"实验室不存在：id={lab_id}")
        for period in periods:
            changed = _upsert_row(
                db, lab, data.weekday, period, start_date, end_date, course_name, teacher, "manual"
            )
            created += 1 if changed else 0
            updated += 0 if changed else 1
    db.commit()
    return {"created": created, "updated": updated, "total": len(data.lab_ids) * len(periods)}


def _rows_to_records(db: Session, headers: list[str], rows: list[list]):
    mapping = {}
    normalized = [str(h or "").strip() for h in headers]
    for field, aliases in HEADER_ALIASES.items():
        for alias in aliases:
            if alias in normalized:
                mapping[field] = normalized.index(alias)
                break
    missing = [f for f in REQUIRED_FIELDS if f not in mapping]
    if missing:
        friendly = {
            "lab": "实验室/课室",
            "weekday": "星期几",
            "period": "节次",
            "start_date": "开始日期",
            "end_date": "结束日期",
            "course_name": "课程名称",
        }
        raise ValueError("表头缺少列：" + "、".join(friendly[m] for m in missing))

    imported = 0
    updated = 0
    skipped = 0
    errors: list[str] = []

    for row_index, row in enumerate(rows, start=2):
        if not row or all(str(v).strip() == "" for v in row if v is not None):
            continue
        try:
            lab_token = row[mapping["lab"]] if mapping["lab"] < len(row) else None
            lab = resolve_lab(db, str(lab_token) if lab_token is not None else "")
            weekday = parse_weekday_value(row[mapping["weekday"]])
            periods = parse_periods_value(row[mapping["period"]])
            start_date = parse_date_value(row[mapping["start_date"]])
            end_date = parse_date_value(row[mapping["end_date"]])
            _validate_range(start_date, end_date)
            course_name = str(row[mapping["course_name"]] or "").strip()
            if not course_name:
                raise ValueError("课程名称为空")
            teacher = None
            if "teacher" in mapping and mapping["teacher"] < len(row):
                teacher = str(row[mapping["teacher"]] or "").strip() or None

            for period in periods:
                changed = _upsert_row(
                    db,
                    lab,
                    weekday,
                    period,
                    start_date,
                    end_date,
                    course_name,
                    teacher,
                    "import",
                )
                imported += 1 if changed else 0
                updated += 0 if changed else 1
        except Exception as e:
            skipped += 1
            errors.append(f"第 {row_index} 行：{e}")
            if len(errors) >= 30:
                errors.append("错误过多，已停止收集（其余行同样处理失败）")
                break

    db.commit()
    return {"imported": imported, "updated": updated, "skipped": skipped, "errors": errors}


def import_file(db: Session, filename: str, content: bytes):
    ext = (filename or "").lower().rsplit(".", 1)[-1]
    if ext == "csv":
        text = None
        for encoding in ("utf-8-sig", "gbk", "utf-8"):
            try:
                text = content.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        if text is None:
            raise BusinessException(message="CSV 编码无法识别，请另存为 UTF-8")
        reader = list(csv.reader(io.StringIO(text)))
        if not reader:
            raise BusinessException(message="文件是空的")
        return _rows_to_records(db, reader[0], reader[1:])

    if ext in ("xlsx", "xlsm"):
        from openpyxl import load_workbook

        wb = load_workbook(io.BytesIO(content), data_only=True, read_only=True)
        ws = wb.active
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        wb.close()
        if not rows:
            raise BusinessException(message="表格是空的")
        return _rows_to_records(db, list(rows[0]), rows[1:])

    raise BusinessException(message="只支持 .csv、.xlsx、.xlsm 文件")


def get_courses_on_date(db: Session, lab_id: int, date_str: str):
    """查某实验室某天生效的全部课程（不筛时段）"""
    try:
        weekday = datetime.strptime(date_str, "%Y-%m-%d").isoweekday()
    except ValueError:
        return []
    return (
        db.query(CourseSchedule)
        .filter(
            CourseSchedule.lab_id == lab_id,
            CourseSchedule.weekday == weekday,
            CourseSchedule.start_date <= date_str,
            CourseSchedule.end_date >= date_str,
        )
        .order_by(CourseSchedule.period)
        .all()
    )


def get_conflicts(db: Session, lab_id: int, date_str: str, start_time: str, end_time: str):
    """查某实验室某天某时段是否撞课表；返回命中的课程列表"""
    try:
        weekday = datetime.strptime(date_str, "%Y-%m-%d").isoweekday()
    except ValueError:
        return []

    rows = (
        db.query(CourseSchedule)
        .filter(
            CourseSchedule.lab_id == lab_id,
            CourseSchedule.weekday == weekday,
            CourseSchedule.start_date <= date_str,
            CourseSchedule.end_date >= date_str,
        )
        .all()
    )
    period_times = get_period_times(db)
    hits = []
    for row in rows:
        rng = period_times.get(row.period)
        if not rng:
            continue
        course_start, course_end = rng
        if course_start < end_time and course_end > start_time:
            hits.append(row)
    return hits


def delete_course(db: Session, course_id: int):
    row = db.query(CourseSchedule).filter(CourseSchedule.id == course_id).first()
    if not row:
        raise BusinessException(message="课表记录不存在")
    db.delete(row)
    db.commit()


def clear_by_lab(db: Session, lab_id: int):
    deleted = db.query(CourseSchedule).filter(CourseSchedule.lab_id == lab_id).delete()
    db.commit()
    return deleted


def clear_all(db: Session):
    deleted = db.query(CourseSchedule).delete()
    db.commit()
    return deleted


def export_rows(db: Session):
    """导出为可直接再导入的 CSV（列与导入模板一致）"""
    rows = (
        db.query(CourseSchedule)
        .order_by(CourseSchedule.lab_id, CourseSchedule.weekday, CourseSchedule.period)
        .all()
    )
    header = ["实验室", "星期几", "节次", "开始日期", "结束日期", "课程名称", "任课老师"]
    output = [header]
    for r in rows:
        lab_name = r.lab.name if r.lab else f"实验室{r.lab_id}"
        output.append(
            [
                lab_name,
                WEEKDAY_TEXT.get(r.weekday, str(r.weekday)),
                str(r.period),
                r.start_date,
                r.end_date,
                r.course_name,
                r.teacher or "",
            ]
        )
    return output
