# 智能实验室预约系统

[简体中文](README.md) | [English](README.en.md)

一个面向高校实验室场景的全栈预约平台：学生在线预约实验室与设备，管理员审核并下发门禁密码，系统同时提供课表导入、预约月历、操作日志，以及一个能查真实数据、能生成预约确认单的 AI 智能助手。

项目定位是**可运行、可演示、可继续扩展的课程/个人项目**，前端使用 Vue 3 + Element Plus，后端使用 FastAPI + MySQL，AI 部分使用 LangGraph + 工具调用 + Chroma 检索增强。

![登录页](docs/images/login.png)

## 功能概览

### 预约主流程
- 学生 / 教师 / 管理员三种角色，JWT 登录鉴权，管理员菜单按角色隔离
- 实验室列表、详情、设备清单、容量与开放时间管理
- 按日期与具体时段预约；支持整间实验室或指定设备
- 人数校验（1 ~ 实验室容量）
- 假期区间禁约、课表占用拦截、开放时间校验、预约冲突检测
- 预约审核：管理员通过 / 拒绝，通过时可填写门禁密码
- 审核列表展示预约人姓名与注册手机号，学生可在「我的预约」查看门禁密码
- 预约取消、状态流转（待审核 / 已通过 / 已拒绝 / 已取消 / 已过期）

### 管理能力
- 实验室、设备、用户 CRUD
- 自助注册开关（关闭后注册接口直接拒绝）
- 账号批量导入 / 导出（CSV / XLSX，角色映射，重复账号跳过）
- 课表导入 / 手动录入 / 导出 / 清空，按“生效区间 + 星期 + 节次”判断占用
- 节次时间可配置（6 个大节的起止时间存数据库，预约拦截与 AI 查询同步生效）
- 预约月历：按大节展示课程、预约、待审数量与放假信息；连续大节合并为一条预约
- 操作日志：登录、预约、审核、增删改、文件上传、AI 对话等动作可筛选统计

### AI 智能助手
- SSE 流式回答，工具调用过程可见
- 6 个 LangGraph 工具：实验室、设备、单实验室占用、跨实验室可约、我的预约、预约确认
- 跨实验室可约查询：一次按容量、开放时间、假期、课表、已有预约过滤
- RAG 知识库 + 数据库真实开放时间双来源，知识库来源可展示
- 服务端待确认单：AI 只生成 `pending_action`，用户点击卡片确认后才真正写预约，15 分钟过期
- 会话持久化、历史会话列表、快捷问题、复制、重新生成、有用/没用反馈
- 每用户限流、历史裁剪、工具结果裁剪、工具调用参数与耗时日志
- 30 条固定评测集：`backend/data/ai_eval_cases.json`

## 技术栈

| 层 | 技术 |
|---|---|
| 前端 | Vue 3、Vite、Element Plus、Vue Router、Axios |
| 后端 | Python 3.12、FastAPI、SQLAlchemy 2、Pydantic Settings、PyJWT、bcrypt |
| 数据库 | MySQL 8（utf8mb4） |
| AI | LangGraph、LangChain OpenAI、Chroma、ONNX bge-small-zh-v1.5、SSE |
| 工程 | PowerShell 本地开发、npm build、GitHub Actions |

## 架构

```mermaid
flowchart LR
  U[浏览器 / Vue 3] -->|REST + SSE| A[FastAPI API 层]
  A --> S[Service 业务层]
  S --> DB[(MySQL)]
  S --> KB[(Chroma 知识库)]
  S --> LLM[OpenAI 兼容大模型]
  S --> FS[本地 uploads / logs]
```

AI 请求链路：

```mermaid
flowchart TD
  Q[用户提问] --> R[限流 / 历史裁剪 / 会话绑定]
  R --> K[知识库检索 + 数据库实验室上下文]
  K --> G[LangGraph: agent ⇄ tools]
  G --> T1[查询实验室 / 设备 / 占用 / 跨实验室可约 / 我的预约]
  G --> T2[create_reservation 生成待确认单]
  T2 --> P[(ai_pending_actions)]
  P --> C[前端确认卡片]
  C -->|用户点击确认| W[真正提交预约 → 待审核]
  G --> SSE[SSE: status / sources / tool / token / action / done]
```

## 快速开始

### 1. 准备环境

- Python 3.12+
- Node.js 20+
- MySQL 8+

创建数据库：

```sql
CREATE DATABASE lab_booking DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 2. 启动后端

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

copy .env.example .env
# 编辑 .env：数据库密码、JWT_SECRET_KEY、LLM_API_KEY
```

下载本地向量模型（约 90MB，未放入仓库）：

```text
来源：HuggingFace / ModelScope 的 bge-small-zh-v1.5 ONNX 版本
目标目录：backend/models/bge-small-zh-v1.5-onnx/
需要文件：model.onnx、tokenizer.json
```

未放置模型时，普通预约功能不受影响，仅 AI 知识库检索不可用。

初始化表与示例数据：

```powershell
# 自动 create_all；插入 8 间实验室与示例设备
python seed_data.py

# 创建管理员（交互式输入密码）
python create_admin.py --username admin --name 管理员
```

启动：

```powershell
python -m uvicorn app.main:app --port 8000
```

健康检查：<http://127.0.0.1:8000/api/health>
Swagger：<http://127.0.0.1:8000/docs>

### 3. 启动前端

```powershell
cd frontend
npm install
npm run dev
```

打开 <http://127.0.0.1:5173>，使用刚才创建的管理员账号登录。

> 自助注册只允许学生 / 教师；管理员必须通过 `create_admin.py` 或后台创建。

### 4. 可选配置

- `backend/data/kb/*.md`：知识库资料，修改后重启会自动重建 Chroma 集合
- `backend/.env` 中的 `LLM_API_KEY`：不填时 AI 对话不可用，其他业务功能不受影响
- 首次查询课表时自动写入默认节次时间，可在「课表导入 → 节次时间设置」修改

## 目录结构

```text
.
├── backend/
│   ├── app/
│   │   ├── api/          # 路由
│   │   ├── models/       # SQLAlchemy 模型
│   │   ├── schemas/      # Pydantic 请求/响应
│   │   ├── services/     # 业务、AI、RAG、课表、月历
│   │   ├── common/       # 统一响应、异常、日志
│   │   ├── utils/        # JWT、密码
│   │   ├── config.py
│   │   └── main.py
│   ├── data/
│   │   ├── kb/           # 知识库 Markdown
│   │   ├── chroma/       # 向量库（本地生成，不入库）
│   │   └── ai_eval_cases.json
│   ├── create_admin.py
│   ├── seed_data.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── views/
│   │   ├── layout/
│   │   └── router/
│   └── package.json
├── docs/
│   ├── ARCHITECTURE.md
│   └── images/
├── .github/workflows/ci.yml
├── LICENSE
└── README.md
```

## 接口与数据

- 所有接口统一挂 `/api` 前缀，响应结构为 `{ code, message, data }`
- 完整接口可通过 Swagger 查看与调试
- 数据表：用户、实验室、设备、预约、假期、课表、节次时间、系统开关、操作日志，以及 AI 的会话 / 消息 / 待确认操作 / 反馈
- 预约状态：`0 待审核 / 1 已通过 / 2 已拒绝 / 3 已取消 / 4 已过期`
- 用户角色：`student`、`teacher`、`admin`

## AI 评测

固定评测集见 [`backend/data/ai_eval_cases.json`](backend/data/ai_eval_cases.json)，覆盖：

- 实验室 / 设备 / 占用 / 我的预约
- 跨实验室可约与容量筛选
- 模糊时间追问、不存在实验室
- 预约确认流程
- 越权（取消、审核、改他人预约）
- 非预约问题拒答
- 知识库开放时间与数据库一致性

每次调整提示词、工具或模型后建议回归一遍，记录工具选择、结论正确性与是否应拒答。

## 安全说明

- **不要提交 `backend/.env`**，仓库只提供 `.env.example`
- 开源前请更换 `JWT_SECRET_KEY`、数据库密码、`LLM_API_KEY`
- 自助注册固定限制为学生 / 教师，管理员需通过脚本创建，避免通过注册接口提权
- 上传目录、日志目录、Chroma 向量库、`node_modules`、`.venv` 均在 `.gitignore` 中
- 当前限流为单进程内存实现，多 worker 部署请替换为 Redis

## 简历可写的亮点

- 独立完成 Vue 3 + FastAPI + MySQL 全栈实验室预约系统，覆盖 RBAC、预约冲突校验、审核流、课表导入、月历聚合与操作审计
- 基于 LangGraph 实现工具调用型 AI 助手，支持 6 个业务工具、SSE 流式输出、RAG 检索增强与知识库来源展示
- 设计服务端待确认单机制，将 AI 写操作从“提示词约束”改为“用户点击确认后落库”，解决大模型误提交问题
- 建立 30 条固定评测集，对工具调用、结论正确性、拒答边界做回归验证

## Roadmap

- [ ] 预约审核消息通知（邮件 / 飞书）
- [ ] 多管理员与细粒度权限
- [ ] 实验室使用统计与报表导出
- [ ] Docker Compose 一键启动
- [ ] AI 评测脚本自动化与指标面板
- [ ] 移动端适配与 PWA

## License

[MIT](LICENSE)
