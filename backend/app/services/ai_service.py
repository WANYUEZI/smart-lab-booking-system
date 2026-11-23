# -*- coding: utf-8 -*-
"""AI 助手：系统提示词、检索增强、限流、会话保存"""

from collections import defaultdict, deque
from datetime import date, timedelta
import json
import logging
import time

from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.models.lab import Lab
from app.models.user import User
from app.schemas.ai import ChatRequest
from app.services import agent_service, ai_conversation_service, kb_service

logger = logging.getLogger(__name__)

MAX_HISTORY = 12          # 最多带 12 条上下文
MAX_MESSAGE_CHARS = 2000  # 单条消息最长 2000 字
RATE_LIMIT = 10           # 每用户每分钟最多 10 次
RATE_WINDOW = 60

_user_hits: dict[int, deque] = defaultdict(deque)

SYSTEM_PROMPT = """你是智能实验室预约系统的助手，回答要简洁。
如果下面提供了实验室资料，请依据资料回答，不要编造资料里没有的规则、时间。
用户预约记录、实验室和设备情况必须通过工具查询，不要凭猜测回答。
如果工具查不到（实验室不存在、没有记录），就如实说明，并建议用户去「实验室列表」或「我的预约」页查看。
即使你会写诗、写代码、翻译、讲故事、算命、闲聊，这些都不做：
只要请求与实验室预约无关，就只回一句“抱歉，我只负责实验室预约相关的问题，你可以问实验室、设备或预约的事。”
回答用简短的中文句子，不要用 Markdown 表格、代码块或标题，列表项用“- ”开头。
"""


def _date_anchor() -> str:
    """把今天/明天/后天的具体日期直接告诉模型，避免它自己推算错日期"""
    weekdays = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
    today = date.today()
    return (
        f"\n今天是 {today.isoformat()}（{weekdays[today.weekday()]}）。"
        f"明天是 {(today + timedelta(days=1)).isoformat()}，"
        f"后天是 {(today + timedelta(days=2)).isoformat()}。"
        "用户说“今天/明天/后天”时直接用上面的日期，不要自己推算；"
        "说“本周五”“下周一”这类，先按上面的今天做推算，并在回复里写出具体日期让用户确认。"
    )


def _check_rate_limit(user_id: int):
    now = time.time()
    hits = _user_hits[user_id]
    while hits and now - hits[0] > RATE_WINDOW:
        hits.popleft()
    if len(hits) >= RATE_LIMIT:
        raise BusinessException(message="提问太频繁了，请等一分钟再试")
    hits.append(now)


def _build_history(data: ChatRequest):
    """过滤合法消息，并限制历史轮数和单条长度"""
    history = []
    for message in data.messages:
        if message.role not in ("user", "assistant"):
            continue
        content = (message.content or "").strip()
        if not content:
            continue
        history.append({"role": message.role, "content": content[:MAX_MESSAGE_CHARS]})
    return history[-MAX_HISTORY:]


def _lab_context(db: Session) -> str:
    """把数据库里的真实开放时间放进提示词，优先级高于知识库，避免两边打架"""
    labs = db.query(Lab).order_by(Lab.id).all()
    if not labs:
        return ""
    lines = ["\n\n以下是系统当前的实验室真实数据（时间、容量以此为准，优先级高于知识库）："]
    for lab in labs[:20]:
        status = "开放" if lab.status == 1 else "停用"
        lines.append(
            f"- 编号 {lab.id}｜{lab.name}｜{lab.location or '未填位置'}｜"
            f"容量 {lab.capacity or '未填'} 人｜{lab.open_time or '未设置'}-{lab.close_time or '未设置'}｜{status}"
        )
    return "\n".join(lines)


def _prepare(history: list, db: Session) -> tuple[str, list[str]]:
    """拼系统提示词：RAG 资料 + 真实实验室数据 + 工具清单 + 日期锚点 + 预约流程"""
    question = next(
        (item["content"] for item in reversed(history) if item["role"] == "user"), ""
    )

    knowledge_result = kb_service.search_with_sources(query=question)
    sources = knowledge_result.get("sources") or []
    system_prompt = SYSTEM_PROMPT
    if knowledge_result.get("content"):
        system_prompt += (
            "\n\n以下是检索到的实验室资料（只作规则参考，具体开放时间以系统数据为准）：\n"
            + knowledge_result["content"]
        )

    system_prompt += _lab_context(db)

    system_prompt += (
        "\n\n你可以调用工具查询真实数据："
        "query_labs（实验室列表，会返回编号）、query_lab_devices（实验室设备）、"
        "query_lab_reservations（某一间实验室某时段的占用）、"
        "find_available_labs（某天某时段所有可约实验室，含容量、假期、课表、预约过滤）、"
        "query_my_reservations（我的预约）。"
        "用户问“明天下午哪里能约”“哪间能放下 20 人”时，优先用 find_available_labs，不要一间一间试。"
        + _date_anchor()
    )

    system_prompt += (
        "\n\n你还可以帮用户预约（create_reservation），严格按下面步骤："
        "\n1. 用户一说要预约某个实验室，先用 query_labs 按名称确认它真的存在（比如“致用楼528”）。"
        "不存在就直接说没有这间，并把现有实验室名称列几个让用户选，不要顺着用户的话继续问日期。"
        "\n2. 信息必须凑齐：实验室、日期、开始时间、结束时间、人数；指定设备时还要设备名称。"
        "人数不明确时问一句“几个人用”，用户没说就按 1 人；缺哪项问哪项，不要瞎猜。"
        "\n3. 时间必须是具体的开始和结束时刻（如 14:00、17:30）。"
        "用户只说“下午”“上午”“晚上”时，必须追问“具体几点到几点”，不能替用户挑时段。"
        "\n4. 实验室名称对不上、匹配到多间时，把候选列出来让用户选，不要自己挑。"
        "\n5. 信息齐了再调用 create_reservation。这个工具只生成“待确认预约卡片”，不会直接写库。"
        "调用后告诉用户：信息已整理成确认卡片，请核对后点击“确认提交预约”；"
        "绝对不能说“已经预约成功”或“已提交”，也不要说“等待审核”这种已提交后才成立的话。"
        "\n6. 用户点击卡片确认后，系统才真正提交并进入待审核；之后可在「我的预约」页查看或取消。"
        "\n7. 你不能取消预约、不能审核预约，也不能修改别人的预约；这类请求让用户去对应页面操作。"
    )
    return system_prompt, sources


def _run_agent_with_retry(
    system_prompt: str, history: list, current_user: User, conversation_id: int | None = None
):
    """整轮重试一次：连接重置、单轮流解析失败就重跑；工具查询无副作用"""
    for attempt in range(2):
        try:
            return agent_service.run_agent(
                system_prompt,
                history,
                current_user.id,
                current_user.name,
                conversation_id=conversation_id,
            )
        except agent_service.GraphRecursionError:
            raise
        except Exception as exc:
            if attempt == 0:
                logger.warning("Agent 执行失败，重试一次：%s", exc)
                time.sleep(1)
            else:
                logger.exception("调用大模型失败")
                if "429" in str(exc):
                    raise BusinessException(message="提问太频繁了，等几秒再问一次")
    raise BusinessException(message="大模型调用失败，请稍后重试")


def _ensure_conversation(db: Session, data: ChatRequest, current_user: User):
    if data.conversation_id:
        messages = ai_conversation_service.get_conversation_messages(
            db, current_user.id, data.conversation_id
        )
        if messages is None:
            raise BusinessException(message="会话不存在")
        return data.conversation_id
    question = next(
        (m.content for m in reversed(data.messages) if m.role == "user"), "新的对话"
    )
    conversation = ai_conversation_service.create_conversation(
        db, current_user.id, (question or "新的对话")[:30]
    )
    return conversation.id


def chat(data: ChatRequest, db: Session, current_user: User):
    if not data.messages:
        raise BusinessException(message="对话内容为空")

    _check_rate_limit(current_user.id)
    history = _build_history(data)
    if not history:
        raise BusinessException(message="请输入您要对话的内容")

    conversation_id = _ensure_conversation(db, data, current_user)
    question = next((m["content"] for m in reversed(history) if m["role"] == "user"), "")
    ai_conversation_service.add_message(db, conversation_id, "user", question)

    system_prompt, sources = _prepare(history, db)

    try:
        content = _run_agent_with_retry(system_prompt, history, current_user, conversation_id)
    except agent_service.GraphRecursionError:
        raise BusinessException(message="查询次数过多，请把问题说得更具体一些")
    except BusinessException:
        raise
    except Exception:
        logger.exception("调用大模型失败")
        raise BusinessException(message="大模型调用失败，请稍后重试")

    if not content:
        raise BusinessException(message="大模型没有返回内容")

    message = ai_conversation_service.add_message(
        db, conversation_id, "assistant", content, {"sources": sources}
    )
    return {
        "content": content,
        "conversation_id": conversation_id,
        "message_id": message.id,
        "sources": sources,
    }


def chat_stream(data: ChatRequest, db: Session, current_user: User):
    """SSE 版：逐段 yield 事件字典

    事件：conversation / status / sources / tool_start / tool_end / action / token / done / error
    """
    if not data.messages:
        yield {"event": "error", "content": "对话内容为空"}
        return

    try:
        _check_rate_limit(current_user.id)
    except BusinessException as exc:
        yield {"event": "error", "content": exc.message}
        return

    history = _build_history(data)
    if not history:
        yield {"event": "error", "content": "请输入您要对话的内容"}
        return

    try:
        conversation_id = _ensure_conversation(db, data, current_user)
    except BusinessException as exc:
        yield {"event": "error", "content": exc.message}
        return

    question = next((m["content"] for m in reversed(history) if m["role"] == "user"), "")
    ai_conversation_service.add_message(db, conversation_id, "user", question)

    system_prompt, sources = _prepare(history, db)
    yield {"event": "conversation", "content": conversation_id}
    yield {"event": "status", "content": "正在思考..."}
    if sources:
        yield {"event": "sources", "content": sources}

    answer_parts = []
    actions = []
    steps = []
    try:
        for event in agent_service.stream_agent(
            system_prompt,
            history,
            current_user.id,
            current_user.name,
            conversation_id=conversation_id,
        ):
            if event.get("event") == "token":
                answer_parts.append(event.get("content") or "")
                yield event
            elif event.get("event") == "action":
                try:
                    actions.append(json.loads(event.get("content") or "{}"))
                except Exception:
                    pass
                yield event
            elif event.get("event") in ("tool_start", "tool_end"):
                steps.append(event.get("content") or "")
                yield event
            elif event.get("event") == "done":
                # 保存完整回答，再把 message_id 一起返回，供反馈使用
                content = "".join(answer_parts).strip()
                message = ai_conversation_service.add_message(
                    db,
                    conversation_id,
                    "assistant",
                    content,
                    {"sources": sources, "steps": steps, "actions": actions},
                )
                yield {
                    "event": "done",
                    "content": {
                        "conversation_id": conversation_id,
                        "message_id": message.id,
                    },
                }
                return
            else:
                yield event
    except agent_service.GraphRecursionError:
        yield {"event": "error", "content": "查询次数过多，请把问题说得更具体一些"}
        return
    except Exception as exc:
        logger.exception("流式调用大模型失败")
        content = (
            "提问太频繁了，等几秒再问一次" if "429" in str(exc) else "大模型调用失败，请稍后重试"
        )
        yield {"event": "error", "content": content}
