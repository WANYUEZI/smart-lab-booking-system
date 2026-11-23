# -*- coding: utf-8 -*-
"""LangGraph 版智能预约 Agent

    START → agent（调模型，看要不要查数据）
              ├─ 有 tool_calls → tools（执行工具）→ 回到 agent
              └─ 没有           → END

两种跑法：
  run_agent()   一次性返回最终文本（POST /api/ai/chat）
  stream_agent() 按事件流式返回（POST /api/ai/chat/stream，SSE）
"""

from typing import List, Iterator, Optional
import json
import logging
import time

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from app.common.exceptions import BusinessException
from app.config import settings
from app.services.agent_tools import build_tools

logger = logging.getLogger(__name__)

# 一轮问答最多走几步（agent→tools→agent 算 2 步），超过就说明模型在死循环
MAX_STEPS = 9

# 工具名 → 给用户看的中文过程文案
TOOL_LABELS = {
    "query_labs": "正在查询实验室",
    "query_lab_devices": "正在查询实验室设备",
    "query_lab_reservations": "正在查询该时段的占用情况",
    "find_available_labs": "正在筛选可预约的实验室",
    "query_my_reservations": "正在查询我的预约",
    "create_reservation": "正在生成预约确认",
}


def get_chat_model(tools, streaming: bool = False):
    """带重试的模型客户端：服务商偶发 5xx 时 max_retries 会自动重试"""
    if not settings.LLM_API_KEY:
        raise BusinessException(message="未获取到大模型的 API Key")

    llm = ChatOpenAI(
        model=settings.LLM_MODEL,
        api_key=settings.LLM_API_KEY,
        base_url=settings.LLM_BASE_URL,
        temperature=0,
        max_retries=2,
        timeout=60,
        # 流式接口必须让模型逐字吐，否则拿到的是一次性 content
        streaming=streaming,
    )
    # bind_tools 把工具定义挂到模型上，模型按需发起调用
    return llm.bind_tools(tools)


def should_continue(state: MessagesState) -> str:
    """条件边：最后一条消息里有没有工具调用"""
    last = state["messages"][-1]
    if isinstance(last, AIMessage) and last.tool_calls:
        return "tools"
    return END


def build_graph(
    user_id: int,
    user_name: str,
    streaming: bool = False,
    conversation_id: int | None = None,
):
    """每个请求按当前用户建一张图（工具要绑定身份，所以不能做成全局单例）"""
    tools = build_tools(user_id, user_name, conversation_id)
    llm_with_tools = get_chat_model(tools, streaming=streaming)

    def agent_node(state: MessagesState):
        """调一次模型：要么直接回答，要么吐出 tool_calls"""
        return {"messages": [llm_with_tools.invoke(state["messages"])]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(tools, handle_tool_errors=True))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")  # 工具执行完回到模型，让它接着想
    return graph.compile()


def to_messages(system_prompt: str, history: list) -> List[BaseMessage]:
    """把前端的 [{role, content}] 转成 LangChain 消息对象"""
    messages: List[BaseMessage] = [SystemMessage(content=system_prompt)]
    for item in history:
        if item["role"] == "user":
            messages.append(HumanMessage(content=item["content"]))
        else:
            messages.append(AIMessage(content=item["content"]))
    return messages


def _label(tool_name: str) -> str:
    return TOOL_LABELS.get(tool_name, f"正在调用 {tool_name}")


def _chunk_text(content) -> str:
    """AIMessageChunk.content 可能是字符串，也可能是 [{'type':'text','text':...}] 列表"""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(item.get("text") or "")
            elif isinstance(item, str):
                parts.append(item)
        return "".join(parts)
    return ""


def _args_hint(tool_name: str, args: dict) -> str:
    """给前端工具轨迹的参数摘要，只取关键字段，避免刷屏"""
    if not isinstance(args, dict):
        return ""
    parts = []
    if args.get("lab_name"):
        parts.append(str(args["lab_name"]))
    if args.get("keyword"):
        parts.append(f"关键词 {args['keyword']}")
    if args.get("equipment_name"):
        parts.append(str(args["equipment_name"]))
    if args.get("date"):
        parts.append(str(args["date"]))
    if args.get("start_time") and args.get("end_time"):
        parts.append(f"{args['start_time']}-{args['end_time']}")
    if args.get("people_count"):
        parts.append(f"{args['people_count']} 人")
    return " · ".join(parts)


def run_agent(
    system_prompt: str,
    history: list,
    user_id: int,
    user_name: str,
    conversation_id: int | None = None,
) -> Optional[str]:
    """一次性跑完，返回最终回答文本"""
    graph = build_graph(user_id, user_name, conversation_id=conversation_id)
    result = graph.invoke(
        {"messages": to_messages(system_prompt, history)},
        config={"recursion_limit": MAX_STEPS},
    )
    last = result["messages"][-1]
    return last.content if isinstance(last.content, str) and last.content.strip() else None


def stream_agent(
    system_prompt: str,
    history: list,
    user_id: int,
    user_name: str,
    conversation_id: int | None = None,
) -> Iterator[dict]:
    """流式跑图，yield 事件：

    {"event": "tool_start", "content": "正在查询实验室（计算机实验室）"}
    {"event": "tool_end",   "content": "查询实验室 完成"}
    {"event": "action",     "content": "{\"action_id\":1,...}"}
    {"event": "token",      "content": "逐字内容"}
    {"event": "done",       "content": ""}
    """
    graph = build_graph(
        user_id, user_name, streaming=True, conversation_id=conversation_id
    )
    tool_started: dict[str, float] = {}

    for mode, chunk in graph.stream(
        {"messages": to_messages(system_prompt, history)},
        config={"recursion_limit": MAX_STEPS},
        # messages：模型吐字；updates：每个节点执行完的状态，用来看工具开始/结束
        stream_mode=["messages", "updates"],
    ):
        if mode == "messages":
            message_chunk, metadata = chunk
            # 只转发 agent 节点的正文，工具节点没有 token
            if (metadata or {}).get("langgraph_node") != "agent":
                continue
            text = _chunk_text(getattr(message_chunk, "content", ""))
            if text:
                yield {"event": "token", "content": text}
            continue

        # mode == "updates"
        for node, value in (chunk or {}).items():
            messages = (value or {}).get("messages") or []
            if node == "agent":
                last = messages[-1] if messages else None
                for call in getattr(last, "tool_calls", None) or []:
                    name = call.get("name", "")
                    hint = _args_hint(name, call.get("args") or {})
                    label = _label(name) + (f"（{hint}）" if hint else "")
                    tool_started[call.get("id") or name] = time.time()
                    logger.info("AI 工具开始：%s 参数=%s", name, call.get("args") or {})
                    yield {"event": "tool_start", "content": label}
            elif node == "tools":
                for item in messages:
                    name = getattr(item, "name", "") or ""
                    label = _label(name).replace("正在", "")
                    elapsed = time.time() - tool_started.get(
                        getattr(item, "tool_call_id", "") or name, time.time()
                    )
                    logger.info("AI 工具结束：%s 耗时=%.2fs", name, elapsed)
                    yield {"event": "tool_end", "content": f"{label} 完成"}

                    # create_reservation 只生成待确认单，前端据此渲染确认卡片
                    try:
                        payload = json.loads(getattr(item, "content", "") or "{}")
                    except Exception:
                        payload = {}
                    if isinstance(payload, dict) and payload.get("待确认") and payload.get("action_id"):
                        yield {
                            "event": "action",
                            "content": json.dumps(payload, ensure_ascii=False),
                        }

    yield {"event": "done", "content": ""}
