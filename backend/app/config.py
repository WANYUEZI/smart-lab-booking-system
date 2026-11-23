from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent  # 后端项目的根路径

# 文件上传配置
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".gif", ".webp",
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".zip",
}


class Settings(BaseSettings):
    # 开源默认值只用于本地体验，部署前必须在 backend/.env 中覆盖
    DATABASE_URL: str = (
        "mysql+pymysql://root:change-me@127.0.0.1:3306/lab_booking"
    )

    # JWT 配置：生产环境务必换成随机长字符串
    JWT_SECRET_KEY: str = "change-me-in-env-before-deploy"
    JWT_EXPIRE_HOURS: int = 24
    JWT_ALGORITHM: str = "HS256"

    # LLM 配置
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "agnes-3.0-flash"
    LLM_BASE_URL: str = "https://api.agnes-ai.cn/v1"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
    )


settings = Settings()
