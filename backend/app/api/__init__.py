from fastapi import APIRouter
from app.api.auth import router as auth_router
from app.api.user import router as user_router
from app.api.files import router as files_router
from app.api.lab import router as lab_router
from app.api.equipment import router as equipment_router
from app.api.reservation import router as reservation_router
from app.api.ai import router as ai_router
from app.api.operation_log import router as operation_log_router
from app.api.holiday import router as holiday_router
from app.api.course import router as course_router
from app.api.calendar import router as calendar_router
from app.api.settings import router as settings_router

api = APIRouter(prefix="/api")

api.include_router(auth_router)
api.include_router(user_router)
api.include_router(files_router)
api.include_router(lab_router)
api.include_router(equipment_router)
api.include_router(reservation_router)
api.include_router(ai_router)
api.include_router(operation_log_router)
api.include_router(holiday_router)
api.include_router(course_router)
api.include_router(calendar_router)
api.include_router(settings_router)
