# 유저 스키마
# TB_USER 테이블 기반 요청/응답 스키마

from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class GoogleLoginRequest(BaseModel):
    """구글 인증 코드 — 프론트엔드에서 받아서 백엔드로 전달."""
    code: str   # Google OAuth2 인증 코드


class UserResponse(BaseModel):
    """로그인 성공 시 반환하는 유저 정보 + JWT 토큰."""
    user_id:      int
    email:        str
    name:         str
    role:         str
    access_token: str   # JWT 토큰
    token_type:   str = "bearer"


class UserInfo(BaseModel):
    """JWT 토큰에서 추출한 유저 정보 — 인증이 필요한 API에서 사용."""
    user_id: int
    email:   str
    name:    str
    role:    str
