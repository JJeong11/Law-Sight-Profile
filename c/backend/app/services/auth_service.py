# 구글 OAuth2 인증 + JWT 발급 서비스

import logging
from datetime import datetime, timedelta
from typing import Optional

import httpx
from jose import JWTError, jwt

from app.core.config import settings
from app.repositories import user_repository

logger = logging.getLogger(__name__)

# Google OAuth2 엔드포인트
GOOGLE_TOKEN_URL    = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"

# JWT 설정
JWT_ALGORITHM  = "HS256"
JWT_EXPIRE_MIN = 60 * 24   # 24시간


class AuthService:

    def __init__(self) -> None:
        user_repository.init_table()

    def get_google_login_url(self) -> str:
        """구글 로그인 URL 반환 — 프론트엔드에서 이 URL로 리디렉트."""
        return (
            "https://accounts.google.com/o/oauth2/v2/auth"
            f"?client_id={settings.GOOGLE_CLIENT_ID}"
            f"&redirect_uri={settings.GOOGLE_REDIRECT_URI}"
            "&response_type=code"
            "&scope=openid email profile"
        )

    async def google_login(self, code: str) -> dict:
        """구글 인증 코드 → 유저 정보 조회 → JWT 발급.

        1. 구글에서 인증 코드를 액세스 토큰으로 교환
        2. 액세스 토큰으로 유저 정보 조회
        3. TB_USER에 저장 또는 갱신
        4. JWT 발급 후 반환
        """
        # 1 — 구글 액세스 토큰 교환
        google_token = await self._exchange_code(code)

        # 2 — 유저 정보 조회
        user_info = await self._get_user_info(google_token)

        google_uid = user_info["id"]
        email      = user_info["email"]
        name       = user_info.get("name", "")

        # 3 — TB_USER 저장 또는 갱신
        user = user_repository.create_or_update(
            google_uid=google_uid,
            email=email,
            name=name,
        )

        # 4 — JWT 발급
        access_token = self._create_jwt(
            user_id=user["user_id"],
            email=email,
            name=name,
            role=user["role"],
        )

        return {
            "user_id":      user["user_id"],
            "email":        email,
            "name":         name,
            "role":         user["role"],
            "access_token": access_token,
            "token_type":   "bearer",
        }

    def verify_token(self, token: str) -> Optional[dict]:
        """JWT 토큰 검증 → 유저 정보 반환. 유효하지 않으면 None."""
        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET_KEY,
                algorithms=[JWT_ALGORITHM],
            )
            return {
                "user_id": payload.get("user_id"),
                "email":   payload.get("email"),
                "name":    payload.get("name"),
                "role":    payload.get("role"),
            }
        except JWTError:
            return None

    # ------------------------------------------------------------------
    # Private
    # ------------------------------------------------------------------

    async def _exchange_code(self, code: str) -> str:
        """구글 인증 코드 → 액세스 토큰 교환."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "code":          code,
                    "client_id":     settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "redirect_uri":  settings.GOOGLE_REDIRECT_URI,
                    "grant_type":    "authorization_code",
                },
            )
            response.raise_for_status()
            return response.json()["access_token"]

    async def _get_user_info(self, access_token: str) -> dict:
        """구글 액세스 토큰 → 유저 정보 조회."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                GOOGLE_USERINFO_URL,
                headers={"Authorization": f"Bearer {access_token}"},
            )
            response.raise_for_status()
            return response.json()

    def _create_jwt(self, user_id: int, email: str, name: str, role: str) -> str:
        """JWT 토큰 생성."""
        expire = datetime.utcnow() + timedelta(minutes=JWT_EXPIRE_MIN)
        payload = {
            "user_id": user_id,
            "email":   email,
            "name":    name,
            "role":    role,
            "exp":     expire,
        }
        return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
