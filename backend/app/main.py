from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi import HTTPException
from fastapi.staticfiles import StaticFiles

from app.database import engine, Base
from app.api import api
from app.common.exceptions import (
    BusinessException,
    business_exception_handler,
    http_exception_handler,
    validation_exception_handler,
    global_exception_handler,
)
from app.config import UPLOAD_DIR
from app.common.log_config import setup_logging
from app.services import kb_service

setup_logging()

# 导入模型，确保 create_all 能找到
from app.models.user import User  # noqa: F401
from app.models.lab import Lab  # noqa: F401
from app.models.equipment import Equipment  # noqa: F401
from app.models.reservation import Reservation  # noqa: F401
from app.models.operation_log import OperationLog  # noqa: F401
from app.models.holiday import Holiday  # noqa: F401
from app.models.course import CourseSchedule  # noqa: F401
from app.models.period_time import PeriodTime  # noqa: F401
from app.models.system_setting import SystemSetting  # noqa: F401
from app.models.ai import AiConversation, AiMessage, AiPendingAction, AiFeedback  # noqa: F401

@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动时预热知识库（加载向量模型 + 首次检索），避免第一个提问要等好几秒"""
    kb_service.warmup()
    yield


app = FastAPI(title="智能实验室预约系统 API", lifespan=lifespan)

# 允许前端跨域访问
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # 允许的前端源，不要直接写 ["*"]
    allow_credentials=True,  # 关键：允许前端携带 Authorization token
    allow_methods=["*"],  # 允许所有请求方法 GET POST PUT DELETE OPTIONS
    allow_headers=["*"],  # 允许所有请求头（包含 Authorization）
)

Base.metadata.create_all(bind=engine)  # 自动帮我们创建数据库和数据库表
app.include_router(api)

# 注册异常处理器
app.add_exception_handler(BusinessException, business_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
# 全局的异常兜底，必须放在最后注册！！
app.add_exception_handler(Exception, global_exception_handler)

# 挂载静态的文件目录 /uploads/xxx.jpg
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


@app.get("/")
def read_root():
    return {"message": "智能实验室预约系统后端服务运行中"}


@app.get("/api/health")
def health_check():
    return {"status": "ok"}
