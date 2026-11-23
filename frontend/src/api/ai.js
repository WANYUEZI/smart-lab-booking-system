import request from '@/utils/request'
import { getToken } from '@/utils/auth'

// 和 axios 的 baseURL 保持一致：.env 里的 /api；fetch 不会自动加前缀，必须自己拼
const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api'

// AI 对话（一次性返回，保留做对照/调试）
export function chatApi(messages, conversationId = null) {
  return request.post('/ai/chat', { messages, conversation_id: conversationId })
}

// 历史会话
export function listConversationsApi() {
  return request.get('/ai/conversations')
}

export function conversationMessagesApi(conversationId) {
  return request.get(`/ai/conversations/${conversationId}`)
}

// 回答反馈：rating = 1 有用 / -1 没用
export function feedbackApi(data) {
  return request.post('/ai/feedback', data)
}

// 待确认预约：用户点确认后才真正写库
export function confirmActionApi(actionId) {
  return request.post(`/ai/actions/${actionId}/confirm`)
}

export function cancelActionApi(actionId) {
  return request.post(`/ai/actions/${actionId}/cancel`)
}

/**
 * AI 对话（SSE 流式）
 * 后端逐条下发 data: {"event":"conversation|status|sources|tool_start|tool_end|action|token|done|error",...}
 *
 * 用 fetch 而不是 EventSource：EventSource 只支持 GET、也带不了 Authorization 头。
 * onEvent 每收到一条事件回调一次，返回的 Promise 在流结束后 resolve。
 */
export async function chatStreamApi(messages, onEvent, conversationId = null) {
  const token = getToken()
  const res = await fetch(`${API_BASE}/ai/chat/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`
    },
    body: JSON.stringify({ messages, conversation_id: conversationId })
  })

  if (!res.ok) {
    throw new Error(`流式接口返回 ${res.status}`)
  }
  if (!res.body) {
    throw new Error('浏览器不支持流式读取')
  }

  const reader = res.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''

  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    // stream:true 保证一个汉字被拆到两个 chunk 时也能正确拼回来
    buffer += decoder.decode(value, { stream: true })

    // SSE 以空行分隔事件；最后一段可能不完整，留在 buffer 里等下一次
    const chunks = buffer.split('\n\n')
    buffer = chunks.pop() || ''

    for (const chunk of chunks) {
      const line = chunk.trim()
      if (!line.startsWith('data:')) continue
      const raw = line.slice(5).trim()
      if (!raw) continue
      try {
        onEvent(JSON.parse(raw))
      } catch (e) {
        // 单条事件解析失败不影响后续
      }
    }
  }
}
