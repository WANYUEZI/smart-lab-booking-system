# 架构说明

## 分层

```text
frontend (Vue 3)
   │  Axios / fetch + SSE
   ▼
api 层（FastAPI Router）
   │  参数接收、鉴权依赖、统一响应
   ▼
service 层
   │  业务规则、事务、AI 编排
   ├── MySQL（业务数据）
   ├── Chroma（知识库向量）
   └── LLM API（对话与工具调用）
```

设计原则：

- 路由只做参数接收与响应封装，业务规则放 `services`
- 模型 / Schema / Service / API 逐层依赖，避免循环引用
- 统一 `BusinessException` 返回业务错误，前端 axios 拦截器统一提示
- 写操作记录 `operation_log`，使用独立 Session，避免业务回滚带走日志

## 数据模型

| 表 | 作用 |
|---|---|
| `users` | 用户与角色（student / teacher / admin） |
| `labs` | 实验室、容量、开放时间、位置、状态 |
| `equipments` | 设备、所属实验室、数量、状态 |
| `reservations` | 预约主表，含人数、设备、门禁密码、状态 |
| `holidays` | 假期区间，区间内禁止预约 |
| `course_schedules` | 课表占用：实验室 + 星期 + 节次 + 生效区间 |
| `period_times` | 6 个大节的起止时间配置 |
| `system_settings` | 系统开关（自助注册） |
| `operation_logs` | 操作审计 |
| `ai_conversations` / `ai_messages` | AI 会话与消息 |
| `ai_pending_actions` | AI 待确认预约（15 分钟过期） |
| `ai_feedback` | 回答反馈 |

## 预约校验顺序

`reservation_service.create_reservation` 依次校验：

1. 实验室存在、状态可用
2. 设备存在且属于该实验室
3. 结束时间晚于开始时间
4. 日期不早于今天；今天时结束时间晚于当前时刻
5. 是否落在假期区间
6. 是否撞课表（生效区间 + 星期 + 节次）
7. 是否在实验室开放时间内
8. 时段冲突：同实验室、同日期、`status in (0,1)`、时间区间相交
9. 人数在 `1 ~ capacity`

冲突判定：

- 预约整间：只与整间预约冲突
- 预约设备：与同一设备预约或整间预约冲突（整间被占时设备也不能约）

## 月历聚合

`calendar_service` 按月返回：

- 实验室与节次时间
- 每天：课程、预约、待审核数量、已通过人数、放假名称
- 前端把连续的大节合并展示为“第 1-2 大节”，不显示订单数

## AI 子系统

### 图结构

```text
START → agent
          ├── 有 tool_calls → tools → agent
          └── 无 tool_calls → END
```

- `MAX_STEPS = 9`
- 工具绑定当前用户与会话，每个请求单独建图
- ToolNode 使用独立短 Session，避免并发共享 SQLAlchemy Session

### 工具

| 工具 | 能力 |
|---|---|
| `query_labs` | 实验室列表 / 位置 / 容量 / 开放时间 |
| `query_lab_devices` | 某实验室设备 |
| `query_lab_reservations` | 单实验室某天占用与课表 |
| `find_available_labs` | 跨实验室可约（容量、假期、课表、预约过滤） |
| `query_my_reservations` | 当前用户预约 |
| `create_reservation` | 生成待确认预约，不直接写库 |

### 写操作安全

```text
模型整理参数
  → create_reservation
  → ai_pending_actions(pending, expires_at)
  → 前端确认卡片
  → POST /api/ai/actions/{id}/confirm
  → reservation_service.create_reservation
  → reservations(status=0 待审核)
```

即使模型被诱导，也只能生成待确认单，不能绕过用户点击直接落库。

### RAG

- 资料：`backend/data/kb/*.md`
- 向量库：Chroma 持久化在 `backend/data/chroma`
- 嵌入：ONNX `bge-small-zh-v1.5`
- 检索：top3，相似度低于 0.5 丢弃
- 内容变化时按 sha1 自动重建集合
- 数据库真实开放时间会动态拼进提示词，优先级高于知识库

## 前端结构

- `layout/Layout.vue`：顶栏、侧边菜单、内容区、AI 悬浮入口
- `views/AiChat.vue`：历史会话、消息流、工具轨迹、来源、确认卡片、反馈
- `views/Calendar.vue`：月历自绘与大节预约
- `views/ReservationAdmin.vue`：审核、电话、门禁密码
- `views/User.vue`：注册开关、批量导入导出、角色管理

## 已知边界

- 限流是进程内内存实现，多 worker 需换 Redis
- 文件上传保存在本地磁盘，生产环境建议对象存储
- AI 依赖外部 OpenAI 兼容服务，未配置 Key 时仅 AI 功能不可用
