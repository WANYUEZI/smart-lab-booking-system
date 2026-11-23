from pydantic import BaseModel, ConfigDict


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    conversation_id: int | None = None


class FeedbackRequest(BaseModel):
    conversation_id: int | None = None
    message_id: int | None = None
    rating: int  # 1 有用 / -1 没用
    comment: str | None = None


class ConversationItem(BaseModel):
    id: int
    title: str
    updated_at: str | None = None

    model_config = ConfigDict(from_attributes=True)


class MessageItem(BaseModel):
    id: int
    role: str
    content: str
    meta: dict | None = None
    created_at: str | None = None
