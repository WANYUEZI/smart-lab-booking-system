import csv
import io
import re

from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.user import (
    UserUpdateRequest,
    UserCreateRequest,
    ChangePasswordRequest,
)
from app.utils.password import verify_password, hash_password
from app.common.exceptions import BusinessException

# 批量导入表头：包含关键字即可
HEADER_ALIASES = {
    "username": ["工号", "学号", "账号", "用户名", "工号/学号"],
    "name": ["姓名", "名字", "真实姓名"],
    "contact": ["联系方式", "邮箱", "手机号", "联系电话", "联系方式（邮箱/手机）"],
    "password": ["密码", "初始密码", "密码/初始密码"],
    "role": ["角色", "身份", "角色（管理员/学生）", "角色（管理员/学生/教师）"],
    "status": ["状态"],
}

REQUIRED_FIELDS = ["username"]

ROLE_MAP = {
    "管理员": "admin",
    "admin": "admin",
    "超级管理员": "admin",
    "学生": "student",
    "本科生": "student",
    "研究生": "student",
    "老师": "teacher",
    "教师": "teacher",
    "teacher": "teacher",
    "student": "student",
    "": "student",
}


def create_user(db: Session, data: UserCreateRequest):
    """管理员新增用户"""
    # 校验用户名是否已存在
    exists = db.query(User).filter(User.username == data.username).first()
    if exists:
        raise BusinessException(message="用户名已存在")

    user = User(
        username=data.username,
        password=hash_password(data.password),
        name=data.name or data.username,
        role=data.role or "student",
        email=data.email,
        phone=data.phone,
        avatar=data.avatar,
        status=1,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_user_by_admin(db: Session, user_id: int, data: UserUpdateRequest):
    """管理员按 id 修改用户"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise BusinessException(message="用户不存在")

    # 只更新传入的非空字段
    if data.name is not None:
        user.name = data.name
    if data.email is not None:
        user.email = data.email
    if data.phone is not None:
        user.phone = data.phone
    if data.avatar is not None:
        user.avatar = data.avatar
    if data.role is not None:
        user.role = data.role
    if data.status is not None:
        user.status = data.status

    db.commit()
    db.refresh(user)
    return user


def delete_user(db: Session, user_id: int):
    """管理员删除用户"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise BusinessException(message="用户不存在")
    db.delete(user)
    db.commit()


def get_user_page(db: Session, page: int, page_size: int, keyword: str = ""):
    """分页查询用户列表"""
    # 构建查询条件（支持按用户名/姓名模糊搜索）
    query = db.query(User)
    if keyword:
        query = query.filter(
            (User.username.like(f"%{keyword}%")) | (User.name.like(f"%{keyword}%"))
        )

    # 总记录数
    total = query.count()

    # 分页查询
    users = (
        query.order_by(User.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {"list": users, "total": total}


def update_user(db: Session, user: User, data: UserUpdateRequest):
    """更新当前登录用户的信息"""
    # 只更新传入的非空字段
    if data.name is not None:
        user.name = data.name
    if data.email is not None:
        user.email = data.email
    if data.phone is not None:
        user.phone = data.phone
    if data.avatar is not None:
        user.avatar = data.avatar

    db.commit()
    db.refresh(user)
    return user


def change_password(db: Session, user: User, data: ChangePasswordRequest):
    """修改当前登录用户的密码"""
    # 校验旧密码是否正确
    if not verify_password(data.old_password, user.password):
        raise BusinessException(message="旧密码错误")

    # 新密码不能和旧密码相同
    if data.old_password == data.new_password:
        raise BusinessException(message="新密码不能与旧密码相同")

    # 更新密码
    user.password = hash_password(data.new_password)
    db.commit()


def _rows_to_users(db: Session, headers: list, rows: list, default_password: str):
    normalized = [str(h or "").strip() for h in headers]
    mapping = {}
    for field, aliases in HEADER_ALIASES.items():
        for alias in aliases:
            if alias in normalized:
                mapping[field] = normalized.index(alias)
                break
    missing = [f for f in REQUIRED_FIELDS if f not in mapping]
    if missing:
        raise ValueError("表头缺少列：工号/学号/账号")

    imported = 0
    skipped = 0
    errors: list[str] = []
    seen = set()

    for row_index, row in enumerate(rows, start=2):
        if not row or all(str(v).strip() == "" for v in row if v is not None):
            continue
        try:
            username = str(row[mapping["username"]] or "").strip()
            if not username:
                raise ValueError("工号为空")
            if username in seen:
                raise ValueError("文件内工号重复")
            seen.add(username)
            if db.query(User).filter(User.username == username).first():
                raise ValueError("库中已存在该工号")

            name = username
            if "name" in mapping and mapping["name"] < len(row):
                name = str(row[mapping["name"]] or "").strip() or username

            email = None
            phone = None
            if "contact" in mapping and mapping["contact"] < len(row):
                contact = str(row[mapping["contact"]] or "").strip()
                if "@" in contact:
                    email = contact
                elif re.fullmatch(r"1[3-9]\d{9}", contact):
                    phone = contact

            password = default_password or ""
            if "password" in mapping and mapping["password"] < len(row):
                password = str(row[mapping["password"]] or "").strip() or password
            if len(password) < 6:
                raise ValueError("密码至少 6 位")

            role_text = ""
            if "role" in mapping and mapping["role"] < len(row):
                role_text = str(row[mapping["role"]] or "").strip()
            if role_text.lower() in ROLE_MAP:
                role = ROLE_MAP[role_text.lower()]
            elif role_text in ROLE_MAP:
                role = ROLE_MAP[role_text]
            else:
                raise ValueError(f"无法识别的角色：{role_text}")

            status = 1
            if "status" in mapping and mapping["status"] < len(row):
                status_text = str(row[mapping["status"]] or "").strip()
                if status_text in ("禁用", "0", "停用"):
                    status = 0

            db.add(
                User(
                    username=username,
                    password=hash_password(password),
                    name=name,
                    role=role,
                    email=email,
                    phone=phone,
                    status=status,
                )
            )
            imported += 1
        except Exception as e:
            skipped += 1
            errors.append(f"第 {row_index} 行：{e}")
            if len(errors) >= 50:
                errors.append("错误过多，已停止收集")
                break

    db.commit()
    return {"imported": imported, "skipped": skipped, "errors": errors}


def import_users(db: Session, filename: str, content: bytes, default_password: str = ""):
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
        return _rows_to_users(db, reader[0], reader[1:], default_password)

    if ext in ("xlsx", "xlsm"):
        from openpyxl import load_workbook

        wb = load_workbook(io.BytesIO(content), data_only=True, read_only=True)
        ws = wb.active
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        wb.close()
        if not rows:
            raise BusinessException(message="表格是空的")
        return _rows_to_users(db, list(rows[0]), rows[1:], default_password)

    raise BusinessException(message="只支持 .csv、.xlsx、.xlsm 文件")


def export_users_csv(db: Session):
    """导出账号（不含密码），可直接改完再导入"""
    rows = db.query(User).order_by(User.id).all()
    output = [["工号", "姓名", "角色", "邮箱", "手机号", "状态"]]
    for u in rows:
        output.append(
            [
                u.username,
                u.name or "",
                "管理员" if u.role == "admin" else ("教师" if u.role == "teacher" else "学生"),
                u.email or "",
                u.phone or "",
                "正常" if u.status == 1 else "禁用",
            ]
        )
    return output

