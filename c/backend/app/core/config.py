# 환경설정 파일
# .env 값을 읽어 애플리케이션에서 공통으로 사용한다.

import os
from dataclasses import dataclass
from dotenv import load_dotenv

CURRENT_DIR = os.path.dirname(__file__)
APP_DIR     = os.path.dirname(CURRENT_DIR)
BACKEND_DIR = os.path.dirname(APP_DIR)
ENV_PATH    = os.path.join(BACKEND_DIR, ".env")

# override=True: 시스템 환경변수보다 .env 파일 우선 (irac 브랜치 방식 채택)
load_dotenv(ENV_PATH, override=True)


@dataclass
class Settings:
    # 애플리케이션 기본 설정
    APP_NAME:    str = os.getenv("APP_NAME",    "LAW-SIGHT API")
    APP_VERSION: str = os.getenv("APP_VERSION", "0.1.0")

    # LLM / 임베딩 모델 관련 설정
    OPENAI_API_KEY:       str = os.getenv("OPENAI_API_KEY",  "")
    OPENAI_MODEL:         str = os.getenv("OPENAI_MODEL",    "gpt-4o")
    EMBEDDING_MODEL_NAME: str = os.getenv("EMBEDDING_MODEL_NAME", "jhgan/ko-sbert-nli")

    # 인덱스 및 데이터 저장 경로
    BASE_DIR:           str = BACKEND_DIR
    DATA_DIR:           str = os.path.join(BACKEND_DIR, "data")
    RAW_DATA_DIR:       str = os.path.join(BACKEND_DIR, "data", "raw")
    PROCESSED_DATA_DIR: str = os.path.join(BACKEND_DIR, "data", "processed")

    # Chroma — .env의 CHROMA_DB_DIR 우선, 없으면 data/chroma (irac 브랜치 기본경로 채택)
    CHROMA_DB_DIR: str = os.getenv(
        "CHROMA_DB_DIR",
        os.path.join(BACKEND_DIR, "data", "chroma"),
    )

    VECTOR_DB_TYPE: str = os.getenv("VECTOR_DB_TYPE", "chroma")
    BM25_INDEX_DIR: str = os.path.join(BACKEND_DIR, "data", "indices", "bm25")
    SQLITE_DB_PATH: str = os.getenv(
        "SQLITE_DB_PATH",
        os.path.join(BACKEND_DIR, "data", "sqlite", "law_sight.db"),
    )

    # 하이브리드 검색 가중치
    BM25_WEIGHT:    float = float(os.getenv("BM25_WEIGHT",    0.5))
    VECTOR_WEIGHT:  float = float(os.getenv("VECTOR_WEIGHT",  0.5))
    DEFAULT_TOP_K:  int   = int(os.getenv("DEFAULT_TOP_K",    5))

    # DB 타입 분기
    DB_TYPE: str = os.getenv("DB_TYPE", "postgresql")

    # PostgreSQL 연결 정보
    PG_HOST:     str = os.getenv("PG_HOST",     "localhost")
    PG_PORT:     int = int(os.getenv("PG_PORT", 5432))
    PG_USER:     str = os.getenv("PG_USER",     "postgres")
    PG_PASSWORD: str = os.getenv("PG_PASSWORD", "")
    PG_DATABASE: str = os.getenv("PG_DATABASE", "lawsight")

    # Google OAuth2 설정
    GOOGLE_CLIENT_ID:     str = os.getenv("GOOGLE_CLIENT_ID",     "")
    GOOGLE_CLIENT_SECRET: str = os.getenv("GOOGLE_CLIENT_SECRET", "")
    GOOGLE_REDIRECT_URI:  str = os.getenv(
        "GOOGLE_REDIRECT_URI",
        "http://localhost:8000/api/v1/auth/google/callback",
    )

    # JWT 설정
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "change-me-in-production")


settings = Settings()
