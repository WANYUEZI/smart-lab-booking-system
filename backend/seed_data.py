"""虚拟数据初始化脚本：插入实验室和设备示例数据（幂等，已存在则跳过）
用法：.venv\\Scripts\\python.exe seed_data.py
"""
from app.database import SessionLocal, engine, Base
from app.models.lab import Lab
from app.models.equipment import Equipment

# 确保表存在
Base.metadata.create_all(bind=engine)

# 实验室示例数据：name/location/capacity/open_time/close_time/description/status
LABS = [
    {"name": "软件工程实验室", "location": "综合实验楼501", "capacity": 40, "open_time": "08:00", "close_time": "20:00", "description": "软件工程实验室，用于软件设计与开发实训", "status": 1},
    {"name": "机器人实验室", "location": "综合实验楼402", "capacity": 20, "open_time": "09:00", "close_time": "17:00", "description": "机器人实验室，配备机械臂与移动机器人", "status": 1},
    {"name": "人工智能实验室", "location": "综合实验楼401", "capacity": 30, "open_time": "08:00", "close_time": "18:00", "description": "人工智能实验室，用于深度学习与模型训练", "status": 1},
    {"name": "生物实验室", "location": "综合实验楼302", "capacity": 20, "open_time": "08:00", "close_time": "18:00", "description": "生物实验室，用于生物实验教学", "status": 1},
    {"name": "化学实验室", "location": "综合实验楼301", "capacity": 20, "open_time": "08:00", "close_time": "18:00", "description": "化学实验室，用于化学实验教学", "status": 1},
    {"name": "物理实验室", "location": "综合实验楼101", "capacity": 40, "open_time": "08:00", "close_time": "18:00", "description": "物理实验室，用于物理实验教学", "status": 1},
    {"name": "电子实验室", "location": "综合实验楼201", "capacity": 30, "open_time": "08:00", "close_time": "20:00", "description": "电子实验室，用于电路设计与电子实训", "status": 1},
    {"name": "计算机实验室", "location": "综合实验楼102", "capacity": 50, "open_time": "08:00", "close_time": "22:00", "description": "计算机实验室，用于计算机基础教学", "status": 1},
]

# 设备示例数据：按实验室名分组，lab_name/name/spec/quantity/status
EQUIPMENTS = {
    "软件工程实验室": [
        {"name": "代码服务器", "spec": "8核/32G", "quantity": 1},
        {"name": "投影仪", "spec": "1080P", "quantity": 2},
        {"name": "显示器", "spec": "27寸2K", "quantity": 40},
        {"name": "开发主机", "spec": "i7/32G/1T SSD", "quantity": 40},
    ],
    "机器人实验室": [
        {"name": "机械臂", "spec": "六轴", "quantity": 4},
        {"name": "移动机器人", "spec": "ROS", "quantity": 6},
    ],
    "人工智能实验室": [
        {"name": "GPU 服务器", "spec": "RTX 4090", "quantity": 2},
        {"name": "训练工作站", "spec": "i9/64G", "quantity": 10},
    ],
    "生物实验室": [
        {"name": "显微镜", "spec": "40倍", "quantity": 20},
        {"name": "培养箱", "spec": "恒温", "quantity": 4},
    ],
    "化学实验室": [
        {"name": "通风橱", "spec": "标准", "quantity": 6},
        {"name": "电子天平", "spec": "0.01g", "quantity": 10},
    ],
    "物理实验室": [
        {"name": "示波器", "spec": "100MHz", "quantity": 12},
        {"name": "万用表", "spec": "数字式", "quantity": 20},
    ],
    "电子实验室": [
        {"name": "焊接台", "spec": "恒温烙铁", "quantity": 15},
        {"name": "信号发生器", "spec": "双通道", "quantity": 8},
    ],
    "计算机实验室": [
        {"name": "学生电脑", "spec": "i5/16G", "quantity": 50},
        {"name": "教师机", "spec": "i7/32G", "quantity": 1},
    ],
}


def main():
    db = SessionLocal()
    try:
        # 插入实验室
        lab_map = {}
        for item in LABS:
            exist = db.query(Lab).filter(Lab.name == item["name"]).first()
            if exist:
                lab_map[item["name"]] = exist
                continue
            lab = Lab(**item)
            db.add(lab)
            db.flush()
            lab_map[item["name"]] = lab
            print(f"新增实验室: {item['name']}")

        # 插入设备（同一实验室下不重复）
        for lab_name, devices in EQUIPMENTS.items():
            lab = lab_map.get(lab_name)
            if not lab:
                continue
            for d in devices:
                exist = (
                    db.query(Equipment)
                    .filter(Equipment.lab_id == lab.id, Equipment.name == d["name"])
                    .first()
                )
                if exist:
                    continue
                eq = Equipment(lab_id=lab.id, name=d["name"], spec=d["spec"], quantity=d["quantity"], status=1)
                db.add(eq)
                print(f"新增设备: {lab_name} / {d['name']}")

        db.commit()
        print("虚拟数据初始化完成")
    finally:
        db.close()


if __name__ == "__main__":
    main()
