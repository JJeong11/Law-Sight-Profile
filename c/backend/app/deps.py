# app/api/deps.py
# FastAPI 공통 의존성 — JWT 인증

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.services.auth_service import AuthService

_bearer = HTTPBearer(auto_error=True)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
) -> dict:
    """
    Authorization: Bearer <token> 헤더에서 JWT를 추출해 검증합니다.
    유효하지 않으면 401을 반환합니다.

    보관함 등 인증이 필요한 엔드포인트에 Depends(get_current_user)로 사용하세요.
    """
    token = credentials.credentials
    service = AuthService()
    user = service.verify_token(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="유효하지 않거나 만료된 토큰입니다.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user
