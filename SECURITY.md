# 安全策略

## 密钥管理

仓库不包含任何生产密钥。以下文件/目录已在 `.gitignore` 中排除：

- `backend/.env`
- `backend/logs/`
- `backend/uploads/`
- `backend/data/chroma/`
- `frontend/node_modules/`
- `frontend/dist/`

首次运行请复制 `backend/.env.example` 为 `backend/.env` 并填写：

- `DATABASE_URL`
- `JWT_SECRET_KEY`（建议 `openssl rand -hex 32`）
- `LLM_API_KEY`

## 权限

- 自助注册只允许 `student` / `teacher`
- 管理员必须通过 `python create_admin.py` 创建
- 管理接口使用 `get_current_admin` 依赖校验角色
- 学生只能查看/取消自己的预约

## 上报漏洞

如果发现安全问题，请通过 GitHub Issues 私下联系维护者，不要公开利用细节。
