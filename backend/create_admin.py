# -*- coding: utf-8 -*-
"""创建管理员账号（开源版的初始化入口）

用法：
    python create_admin.py
    python create_admin.py --username admin --name 管理员
"""

import argparse
import getpass

from app.database import Base, SessionLocal, engine
from app.models.user import User
from app.utils.password import hash_password


def main():
    parser = argparse.ArgumentParser(description="创建管理员账号")
    parser.add_argument("--username", required=True, help="登录账号")
    parser.add_argument("--name", default="系统管理员", help="显示姓名")
    parser.add_argument("--phone", default="", help="手机号（可选）")
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    password = getpass.getpass("请输入管理员密码：")
    if len(password) < 6:
        raise SystemExit("密码至少 6 位")

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == args.username).first()
        if user:
            if user.role != "admin":
                raise SystemExit(f"账号 {args.username} 已存在且不是管理员")
            user.password = hash_password(password)
            user.name = args.name
            user.phone = args.phone or user.phone
            db.commit()
            print(f"管理员 {args.username} 密码已更新")
            return
        user = User(
            username=args.username,
            password=hash_password(password),
            name=args.name,
            role="admin",
            phone=args.phone or None,
            status=1,
        )
        db.add(user)
        db.commit()
        print(f"管理员 {args.username} 创建成功")
    finally:
        db.close()


if __name__ == "__main__":
    main()
