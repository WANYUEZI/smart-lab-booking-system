<template>
  <div class="ai-page">
    <aside class="history-panel">
      <div class="history-head">
        <div>
          <div class="history-title">对话记录</div>
          <div class="history-sub">保存在账号里，换设备也能看</div>
        </div>
        <el-button circle size="small" @click="startNewChat" title="新对话">
          <span class="plus">＋</span>
        </el-button>
      </div>
      <div class="history-list">
        <button
          v-for="item in conversations"
          :key="item.id"
          :class="['history-item', { active: item.id === conversationId }]"
          @click="loadConversation(item.id)"
        >
          <span class="history-item-title">{{ item.title }}</span>
          <span class="history-item-time">{{ item.updated_at }}</span>
        </button>
        <div v-if="!conversations.length" class="history-empty">还没有历史对话</div>
      </div>
    </aside>

    <el-card class="ai-card" body-class="chat-body">
      <template #header>
        <div class="card-header">
          <div class="brand">
            <div class="brand-mark">AI</div>
            <div>
              <div class="brand-title">实验室智能助手</div>
              <div class="brand-sub">查实验室 · 查设备 · 帮你预约</div>
            </div>
          </div>
          <el-tag v-if="loading" size="small" effect="plain">正在回答</el-tag>
        </div>
      </template>

      <div ref="msgBoxRef" class="msg-box">
        <div v-if="showWelcome" class="welcome">
          <div class="welcome-icon">✦</div>
          <div class="welcome-title">今天想查点什么？</div>
          <div class="welcome-sub">可以直接问实验室、设备、占用情况，也可以让我帮你预约</div>
        </div>

        <div v-for="(msg, index) in messages" :key="msg.key || index" :class="['msg-row', msg.role]">
          <div v-if="msg.role === 'assistant'" class="avatar">AI</div>
          <div class="bubble-wrap">
            <div class="bubble">
              <div v-if="msg.steps && msg.steps.length" class="steps">
                <div v-for="(step, i) in msg.steps" :key="i" :class="['step', step.state]">
                  <span v-if="step.state === 'running'" class="dot" />
                  <span v-else-if="step.state === 'done'" class="tick">✓</span>
                  {{ step.text }}
                </div>
              </div>

              <span v-if="msg.content">{{ msg.content }}</span>
              <span v-else-if="msg.streaming" class="typing">正在思考...</span>
              <span v-if="msg.streaming && msg.content" class="cursor">▋</span>
            </div>

            <div v-if="msg.sources && msg.sources.length" class="sources">
              依据：
              <span v-for="s in msg.sources" :key="s" class="source-chip">{{ s }}</span>
            </div>

            <div v-if="msg.actions && msg.actions.length" class="action-list">
              <div v-for="action in msg.actions" :key="action.action_id" class="action-card">
                <div class="action-head">
                  <span class="action-title">待确认预约</span>
                  <span :class="['action-status', action.status]">{{ actionStatusText(action.status) }}</span>
                </div>
                <div class="action-desc">{{ action['预约信息'] }}</div>
                <div v-if="action.error" class="action-error">{{ action.error }}</div>
                <div v-if="action.status === 'pending'" class="action-actions">
                  <el-button type="primary" size="small" @click="confirmAction(action)">
                    确认提交预约
                  </el-button>
                  <el-button size="small" @click="cancelAction(action)">取消</el-button>
                </div>
                <div v-else-if="action.status === 'confirmed'" class="action-result">
                  已提交，等待管理员审核，可在「我的预约」查看
                </div>
              </div>
            </div>

            <div v-if="msg.role === 'assistant' && !msg.streaming && msg.content" class="msg-tools">
              <button class="tool-btn" @click="copyMessage(msg)">复制</button>
              <button
                v-if="index === lastAssistantIndex"
                class="tool-btn"
                :disabled="loading"
                @click="regenerate(index)"
              >
                重新生成
              </button>
              <template v-if="msg.messageId && !msg.welcome">
                <span class="fb-divider" />
                <button
                  :class="['tool-btn', { active: msg.feedback === 1 }]"
                  title="有用"
                  @click="sendFeedback(msg, 1)"
                >
                  👍 有用
                </button>
                <button
                  :class="['tool-btn', { active: msg.feedback === -1 }]"
                  title="没用"
                  @click="sendFeedback(msg, -1)"
                >
                  👎 没用
                </button>
              </template>
            </div>
          </div>
        </div>
      </div>

      <div class="quick-bar">
        <button
          v-for="q in quickQuestions"
          :key="q"
          class="quick-chip"
          :disabled="loading"
          @click="askQuick(q)"
        >
          {{ q }}
        </button>
      </div>

      <div class="input-bar">
        <el-input
          v-model="inputText"
          type="textarea"
          :rows="2"
          resize="none"
          placeholder="问问实验室怎么预约、开放时间、设备情况..."
          @keydown.enter.exact.prevent="handleSend"
        />
        <el-button
          type="primary"
          :loading="loading"
          :disabled="!inputText.trim()"
          @click="handleSend"
        >
          发送
        </el-button>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, nextTick, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  chatStreamApi,
  listConversationsApi,
  conversationMessagesApi,
  feedbackApi,
  confirmActionApi,
  cancelActionApi
} from '@/api/ai'

const conversations = ref([])
const conversationId = ref(null)
const messages = ref([])
const inputText = ref('')
const loading = ref(false)
const msgBoxRef = ref(null)
let msgKey = 0

const quickQuestions = [
  '明天下午有哪些实验室能约？',
  '计算机实验室有什么设备？',
  '我的预约有哪些？',
  '帮我预约计算机实验室'
]

const showWelcome = computed(() => !messages.value.some((m) => m.role === 'user'))

const lastAssistantIndex = computed(() => {
  for (let i = messages.value.length - 1; i >= 0; i -= 1) {
    const item = messages.value[i]
    if (item.role === 'assistant' && item.content && !item.streaming) return i
  }
  return -1
})

const nextKey = () => {
  msgKey += 1
  return `m${msgKey}`
}

const scrollToBottom = async () => {
  await nextTick()
  if (msgBoxRef.value) {
    msgBoxRef.value.scrollTop = msgBoxRef.value.scrollHeight
  }
}

const loadConversations = async () => {
  try {
    const res = await listConversationsApi()
    conversations.value = res.data || []
  } catch (e) {
    // 历史会话加载失败不影响正常聊天
  }
}

const startNewChat = () => {
  conversationId.value = null
  messages.value = []
  inputText.value = ''
  scrollToBottom()
}

const loadConversation = async (id) => {
  if (loading.value || id === conversationId.value) return
  try {
    const res = await conversationMessagesApi(id)
    conversationId.value = id
    const list = (res.data || []).map((m) => ({
      key: nextKey(),
      role: m.role,
      content: m.content,
      messageId: m.id,
      steps: (m.meta && m.meta.steps) || [],
      sources: (m.meta && m.meta.sources) || [],
      actions: [],
      streaming: false,
      feedback: 0
    }))
    messages.value = list.length ? list : []
    await scrollToBottom()
  } catch (e) {
    ElMessage.error(e?.message || '读取历史会话失败')
  }
}

const buildPayload = () =>
  messages.value
    .filter((m) => !m.streaming && !m.welcome && m.content && m.role !== 'system')
    .map((m) => ({ role: m.role, content: m.content }))

const pushUser = (text) => {
  messages.value.push({ key: nextKey(), role: 'user', content: text })
}

const pushReply = () => {
  const reply = {
    key: nextKey(),
    role: 'assistant',
    content: '',
    steps: [],
    sources: [],
    actions: [],
    streaming: true,
    messageId: null,
    feedback: 0
  }
  messages.value.push(reply)
  return reply
}

const resetStepsForContent = (reply) => {
  reply.steps = reply.steps.filter((s) => s.state !== 'running')
}

const send = async (appendUser = true) => {
  if (loading.value) return
  const text = inputText.value.trim()
  if (!text) return
  if (appendUser) pushUser(text)
  inputText.value = ''
  loading.value = true
  const reply = pushReply()
  await scrollToBottom()

  try {
    await chatStreamApi(
      buildPayload(),
      (event) => {
        switch (event.event) {
          case 'conversation':
            conversationId.value = Number(event.content)
            break
          case 'status':
            if (!reply.steps.length) {
              reply.steps = [{ text: event.content, state: 'running' }]
            }
            break
          case 'sources':
            reply.sources = Array.isArray(event.content) ? event.content : []
            break
          case 'tool_start':
            reply.steps.push({ text: event.content, state: 'running' })
            break
          case 'tool_end': {
            const last = [...reply.steps].reverse().find((s) => s.state === 'running')
            if (last) {
              last.text = event.content
              last.state = 'done'
            }
            break
          }
          case 'action': {
            try {
              const action = JSON.parse(event.content)
              reply.actions.push({ ...action, status: 'pending', error: '' })
            } catch (e) {
              // 忽略单条解析失败
            }
            break
          }
          case 'token':
            resetStepsForContent(reply)
            reply.content += event.content
            break
          case 'done':
            reply.streaming = false
            if (event.content && typeof event.content === 'object') {
              reply.messageId = event.content.message_id || null
              if (event.content.conversation_id) {
                conversationId.value = event.content.conversation_id
              }
            }
            break
          case 'error':
            reply.streaming = false
            reply.content = event.content || '出错了，请稍后再试'
            break
          default:
            break
        }
        scrollToBottom()
      },
      conversationId.value
    )
    if (reply.streaming) reply.streaming = false
    if (!reply.content && !reply.actions.length) {
      reply.content = '没有查到相关信息，可以换个说法再问一次'
    }
  } catch (e) {
    reply.streaming = false
    if (!reply.content) reply.content = '请求失败，请检查后端服务后重试'
    ElMessage.error(e?.message || '请求失败，请检查后端服务')
  } finally {
    loading.value = false
    await scrollToBottom()
    loadConversations()
  }
}

const handleSend = () => send(true)

const askQuick = (question) => {
  inputText.value = question
  send(true)
}

const regenerate = async (index) => {
  if (loading.value) return
  let userText = ''
  for (let i = index - 1; i >= 0; i -= 1) {
    if (messages.value[i].role === 'user') {
      userText = messages.value[i].content
      break
    }
  }
  if (!userText) return
  messages.value.splice(index, 1)
  inputText.value = userText
  await send(false)
}

const copyMessage = async (msg) => {
  try {
    await navigator.clipboard.writeText(msg.content)
    ElMessage.success('已复制')
  } catch (e) {
    ElMessage.error('复制失败，请手动选择文字')
  }
}

const sendFeedback = async (msg, rating) => {
  if (!msg.messageId) return
  try {
    await feedbackApi({
      conversation_id: conversationId.value,
      message_id: msg.messageId,
      rating
    })
    msg.feedback = rating
    ElMessage.success('感谢反馈')
  } catch (e) {
    ElMessage.error('反馈提交失败')
  }
}

const actionStatusText = (status) => {
  const map = {
    pending: '待确认',
    loading: '提交中',
    confirmed: '已提交',
    cancelled: '已取消',
    failed: '提交失败'
  }
  return map[status] || status
}

const confirmAction = async (action) => {
  if (action.status !== 'pending') return
  action.status = 'loading'
  try {
    const res = await confirmActionApi(action.action_id)
    action.status = 'confirmed'
    action.result = res.data
    ElMessage.success('预约已提交，等待管理员审核')
    loadConversations()
  } catch (e) {
    action.status = 'failed'
    action.error = e?.message || '提交失败，请重试'
    ElMessage.error(action.error)
  }
}

const cancelAction = async (action) => {
  if (action.status !== 'pending') return
  try {
    await cancelActionApi(action.action_id)
    action.status = 'cancelled'
    ElMessage.info('已取消本次预约确认')
  } catch (e) {
    ElMessage.error(e?.message || '取消失败')
  }
}

onMounted(async () => {
  messages.value = []
  await loadConversations()
})
</script>

<style scoped>
.ai-page {
  display: flex;
  gap: 16px;
  height: calc(100vh - 100px);
  min-height: 520px;
}

.history-panel {
  width: 228px;
  flex-shrink: 0;
  background: #fff;
  border: 1px solid #e6ebf5;
  border-radius: 14px;
  box-shadow: 0 8px 24px rgba(31, 51, 97, 0.06);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.history-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 14px 12px;
  border-bottom: 1px solid #eff3f9;
}

.history-title {
  font-size: 15px;
  font-weight: 600;
  color: #24304a;
}

.history-sub {
  margin-top: 4px;
  font-size: 11px;
  color: #94a0b8;
}

.plus {
  font-size: 16px;
  line-height: 1;
}

.history-list {
  flex: 1;
  overflow-y: auto;
  padding: 10px;
}

.history-item {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 10px;
  margin-bottom: 6px;
  border: 0;
  border-radius: 10px;
  background: transparent;
  text-align: left;
  cursor: pointer;
  transition: background 0.2s;
}

.history-item:hover {
  background: #f4f7fe;
}

.history-item.active {
  background: linear-gradient(135deg, #eef3ff, #e8f7fb);
}

.history-item-title {
  font-size: 13px;
  color: #34425e;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.history-item-time {
  font-size: 11px;
  color: #9aa6be;
}

.history-empty {
  padding: 24px 8px;
  text-align: center;
  font-size: 12px;
  color: #a2acc0;
}

.ai-card {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  border: 1px solid #e6ebf5;
  border-radius: 14px;
  overflow: hidden;
}

:deep(.chat-body) {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
  padding: 0;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 2px 4px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
}

.brand-mark {
  width: 38px;
  height: 38px;
  border-radius: 11px;
  display: grid;
  place-items: center;
  background: linear-gradient(135deg, #4a6cf7, #22b8cf);
  color: #fff;
  font-weight: 700;
  font-size: 13px;
  box-shadow: 0 6px 14px rgba(74, 108, 247, 0.3);
}

.brand-title {
  font-size: 15px;
  font-weight: 600;
  color: #24304a;
}

.brand-sub {
  margin-top: 2px;
  font-size: 11px;
  color: #93a0b8;
}

.msg-box {
  flex: 1;
  overflow-y: auto;
  padding: 18px 18px 6px;
  background: radial-gradient(circle at 100% 0, #f2f6ff 0, transparent 42%), #fbfcff;
}

.welcome {
  padding: 34px 0 18px;
  text-align: center;
}

.welcome-icon {
  width: 54px;
  height: 54px;
  margin: 0 auto 12px;
  border-radius: 18px;
  display: grid;
  place-items: center;
  font-size: 24px;
  color: #4a6cf7;
  background: linear-gradient(135deg, #eef3ff, #e9f8fb);
}

.welcome-title {
  font-size: 19px;
  font-weight: 600;
  color: #26334d;
}

.welcome-sub {
  margin-top: 8px;
  font-size: 13px;
  color: #8c99b2;
}

.msg-row {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  margin-bottom: 16px;
}

.msg-row.user {
  justify-content: flex-end;
}

.msg-row.assistant {
  justify-content: flex-start;
}

.avatar {
  width: 32px;
  height: 32px;
  flex-shrink: 0;
  border-radius: 10px;
  display: grid;
  place-items: center;
  font-size: 11px;
  font-weight: 700;
  color: #fff;
  background: linear-gradient(135deg, #4a6cf7, #22b8cf);
}

.bubble-wrap {
  max-width: 76%;
  min-width: 0;
}

.msg-row.user .bubble-wrap {
  max-width: 70%;
}

.bubble {
  padding: 11px 14px;
  border-radius: 12px;
  line-height: 1.7;
  white-space: pre-wrap;
  word-break: break-word;
  font-size: 14px;
}

.msg-row.assistant .bubble {
  background: #fff;
  color: #303b52;
  border: 1px solid #e9eef8;
  box-shadow: 0 4px 14px rgba(38, 58, 102, 0.05);
}

.msg-row.user .bubble {
  background: linear-gradient(135deg, #4a6cf7, #6a86ff);
  color: #fff;
  box-shadow: 0 6px 16px rgba(74, 108, 247, 0.22);
}

.steps {
  margin-bottom: 7px;
  padding-bottom: 7px;
  border-bottom: 1px dashed #e6ecf7;
  font-size: 12px;
  color: #8793ab;
}

.step {
  display: flex;
  align-items: center;
  gap: 5px;
  line-height: 1.8;
}

.step.done {
  color: #19a97b;
}

.dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #4a6cf7;
  animation: blink 1s infinite;
}

.tick {
  color: #19a97b;
}

@keyframes blink {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.2;
  }
}

.typing {
  color: #98a4ba;
}

.cursor {
  color: #4a6cf7;
  animation: blink 1s infinite;
}

.sources {
  margin-top: 6px;
  font-size: 11px;
  color: #98a4ba;
}

.source-chip {
  display: inline-block;
  margin-right: 5px;
  padding: 1px 7px;
  border-radius: 20px;
  background: #f0f4ff;
  color: #5d78d6;
}

.action-list {
  margin-top: 8px;
}

.action-card {
  padding: 12px 14px;
  border-radius: 12px;
  background: linear-gradient(135deg, #f6f9ff, #f5fbfd);
  border: 1px solid #dbe5ff;
}

.action-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 6px;
}

.action-title {
  font-size: 13px;
  font-weight: 600;
  color: #2f4270;
}

.action-status {
  font-size: 11px;
  padding: 1px 8px;
  border-radius: 20px;
  background: #fff3e6;
  color: #d68021;
}

.action-status.confirmed {
  background: #e9f9f2;
  color: #129a6c;
}

.action-status.cancelled,
.action-status.failed {
  background: #f2f3f7;
  color: #8b96ab;
}

.action-desc {
  font-size: 13px;
  color: #44506b;
  line-height: 1.6;
}

.action-error {
  margin-top: 6px;
  font-size: 12px;
  color: #e05c5c;
}

.action-actions {
  margin-top: 10px;
  display: flex;
  gap: 8px;
}

.action-result {
  margin-top: 8px;
  font-size: 12px;
  color: #129a6c;
}

.msg-tools {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 6px;
  padding-left: 2px;
}

.tool-btn {
  border: 0;
  background: transparent;
  padding: 2px 4px;
  font-size: 12px;
  color: #98a4ba;
  cursor: pointer;
  border-radius: 6px;
}

.tool-btn:hover {
  color: #4a6cf7;
  background: #f2f5ff;
}

.tool-btn.active {
  color: #4a6cf7;
}

.tool-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.fb-divider {
  width: 1px;
  height: 12px;
  background: #e6ebf5;
}

.quick-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 10px 18px 0;
  border-top: 1px solid #f0f3f9;
  background: #fff;
}

.quick-chip {
  border: 1px solid #e1e8f6;
  background: #f7f9ff;
  color: #5e6d8c;
  font-size: 12px;
  padding: 5px 10px;
  border-radius: 20px;
  cursor: pointer;
  transition: all 0.2s;
}

.quick-chip:hover {
  border-color: #bfcdf6;
  color: #4a6cf7;
  background: #fff;
  transform: translateY(-1px);
}

.quick-chip:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.input-bar {
  display: flex;
  gap: 12px;
  align-items: flex-end;
  padding: 10px 18px 16px;
  background: #fff;
}

.input-bar :deep(.el-textarea__inner) {
  border-radius: 10px;
}

@media (max-width: 900px) {
  .history-panel {
    display: none;
  }
}
</style>
