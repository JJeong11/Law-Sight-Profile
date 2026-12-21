# LAW-SIGHT FastAPI 서버 엔트리포인트
# 실행 예시:
#   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.routes_analysis        import router as analysis_router
from app.api.v1.routes_search          import router as search_router
from app.api.v1.routes_documents       import router as documents_router
from app.api.v1.routes_analysis_result import router as analysis_result_router
from app.api.v1.routes_auth            import router as auth_router
from app.api.v1.routes_glossary        import router as glossary_router
from app.core.config import settings


def create_app() -> FastAPI:
    """FastAPI 앱 팩토리 함수"""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="LAW-SIGHT 백엔드 API 서버",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 라우터 등록
    app.include_router(auth_router,            prefix="/api/v1/auth",             tags=["auth"])
    app.include_router(analysis_router,        prefix="/api/v1/analysis",          tags=["analysis"])
    app.include_router(analysis_result_router, prefix="/api/v1/analysis/results",  tags=["analysis-results"])
    app.include_router(search_router,          prefix="/api/v1/search",            tags=["search"])
    app.include_router(documents_router,       prefix="/api/v1/documents",         tags=["documents"])
    app.include_router(glossary_router,        prefix="/api/v1/glossary",          tags=["glossary"])
    @app.get("/health")
    def health_check() -> dict:
        """서버 상태 확인용 엔드포인트"""
        return {"status": "ok", "app": settings.APP_NAME, "version": settings.APP_VERSION}

    return app


app = create_app()
