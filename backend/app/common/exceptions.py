import logging

from fastapi import Request, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.common.response import Response

logger = logging.getLogger(__name__)


class BusinessException(Exception):
    """业务异常，用于主动抛出业务错误"""

    def __init__(self, message: str, code: int = 400):
        self.message = message
        self.code = code


async def business_exception_handler(request: Request, exc: BusinessException):
    """业务异常处理器"""
    return JSONResponse(
        status_code=exc.code,
        content=Response.error(code=exc.code, message=exc.message).model_dump(),
    )


async def http_exception_handler(request: Request, exc: HTTPException):
    """HTTP异常处理器（401/403/404等）"""
    return JSONResponse(
        status_code=exc.status_code,
        content=Response.error(
            code=exc.status_code, message=exc.detail
        ).model_dump(),
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """参数校验异常处理器"""
    errors = exc.errors()
    msg = errors[0]["loc"][-1] + ": " + errors[0]["msg"] if errors else "参数错误"
    return JSONResponse(
        status_code=422,
        content=Response.error(code=422, message=msg).model_dump(),
    )


async def global_exception_handler(request: Request, exc: Exception):
    """兜底全局异常处理器"""
    logger.exception("未捕获异常 %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content=Response.error(code=500, message="服务器内部错误").model_dump(),
    )
