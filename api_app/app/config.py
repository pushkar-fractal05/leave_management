import os
from dotenv import load_dotenv

load_dotenv()
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]


class Config:
    SECRET_KEY = os.getenv("API_SECRET_KEY", "local-api-secret-change-me")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "local-jwt-secret-change-me")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'leave_management.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_ACCESS_TOKEN_EXPIRES = 30 * 60
    CACHE_TYPE = "SimpleCache"
    CACHE_DEFAULT_TIMEOUT = 30
    SWAGGER = {"title": "Employee Leave Management API", "uiversion": 3}
