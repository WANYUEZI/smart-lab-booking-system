# 贡献指南

欢迎提交 Issue 或 Pull Request。

## 本地开发

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env

cd ..\frontend
npm install
```

## 提交前检查

```powershell
cd backend
python -m compileall app

cd ..\frontend
npm run build
```

## 约定

- 不提交 `backend/.env`、日志、上传文件、Chroma 数据、`node_modules`
- 修改预约规则时同步更新 README / docs / 项目搭建记录
- 修改 AI 工具或提示词后，用 `backend/data/ai_eval_cases.json` 做一轮回归
- 一个 PR 只做一件事，提交信息用中文或英文均可
