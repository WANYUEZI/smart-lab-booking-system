import json

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.ai import ChatRequest, FeedbackRequest
from app.services import ai_conversation_service, ai_service, operation_log_service

router = APIRouter(prefix="/ai", tags=["AI相关的API"])


def _question(data: ChatRequest) -> str:
    if data.messages:
        # 最后一条用户消息即本次提问
        for msg in reversed(data.messages):
            if msg.role == "user":
                return (msg.content or "")[:200]
    return ""


@router.post("/chat")
def chat(
    data: ChatRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """一次性返回（保留，方便用 Apifox/curl 对照调试）"""
    try:
        message = ai_service.chat(data, db, current_user)
    except Exception as e:
        operation_log_service.log(
            "ai_chat",
            success=False,
            detail={"question": _question(data), "reason": str(e)[:200]},
            request=request,
            user=current_user,
        )
        raise
    operation_log_service.log(
        "ai_chat",
        detail={"question": _question(data)},
        request=request,
        user=current_user,
    )
    return Response.success(data=message)


@router.get("/conversations")
def list_conversations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """当前用户的 AI 历史会话"""
    return Response.success(
        data=ai_conversation_service.list_conversations(db, current_user.id)
    )


@router.get("/conversations/{conversation_id}")
def conversation_messages(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return Response.success(
        data=ai_conversation_service.get_conversation_messages(
            db, current_user.id, conversation_id
        )
    )


@router.post("/feedback")
def feedback(
    data: FeedbackRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ai_conversation_service.save_feedback(db, current_user, data)
    return Response.success(message="感谢反馈")


@router.post("/actions/{action_id}/confirm")
def confirm_action(
    action_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """用户点击确认卡片后，才真正写入预约"""
    return Response.success(
        data=ai_conversation_service.confirm_action(db, current_user, action_id)
    )


@router.post("/actions/{action_id}/cancel")
def cancel_action(
    action_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return Response.success(
        data=ai_conversation_service.cancel_action(db, current_user, action_id)
    )


@router.post("/chat/stream")
def chat_stream(
    data: ChatRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """SSE 流式返回：data: {"event":"token","content":"..."}\\n\\n"""

    # 先把执行者信息取出来，生成器里 current_user 可能已经脱离会话
    user_id = current_user.id
    username = current_user.username
    user_name = current_user.name
    question = _question(data)

    def event_generator():
        success = True
        reason = None
        tool_trace = []
        conversation_id = data.conversation_id
        try:
            for event in ai_service.chat_stream(data, db, current_user):
                event_name = event.get("event")
                if event_name == "error":
                    success = False
                    reason = event.get("content")
                elif event_name == "conversation":
                    conversation_id = event.get("content")
                elif event_name in ("tool_start", "tool_end"):
                    tool_trace.append(
                        {"type": event_name, "detail": (event.get("content") or "")[:200]}
                    )
                # ensure_ascii=False：中文直接下发，前端不用再解转义
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        finally:
            detail = {
                "question": question,
                "stream": True,
                "conversation_id": conversation_id,
                "tools": tool_trace,
            }
            if reason:
                detail["reason"] = reason
            operation_log_service.log(
                "ai_chat",
                success=success,
                detail=detail,
                request=request,
                user_id=user_id,
                username=username,
                user_name=user_name,
            )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            # 让 nginx 之类的反代别缓冲，逐条下发
            "X-Accel-Buffering": "no",
        },
    )
