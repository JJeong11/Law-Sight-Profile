# 구글 OAuth2 인증 라우터

from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse

from app.schemas.user import GoogleLoginRequest, UserResponse
from app.services.auth_service import AuthService

router = APIRouter()


@router.get("/google")
def google_login_redirect():
    """구글 로그인 페이지로 리디렉트."""
    service = AuthService()
    login_url = service.get_google_login_url()
    return RedirectResponse(url=login_url)


@router.get("/google/callback")
async def google_callback(code: str):
    """구글 인증 완료 후 콜백 — 코드를 받아서 JWT 발급."""
    try:
        service = AuthService()
        result = await service.google_login(code=code)
        return result
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"구글 로그인 실패: {str(e)}")


@router.post("/google", response_model=UserResponse)
async def google_login(request: GoogleLoginRequest):
    """프론트엔드에서 직접 인증 코드를 전달하는 방식."""
    try:
        service = AuthService()
        result = await service.google_login(code=request.code)
        return result
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"구글 로그인 실패: {str(e)}")


@router.get("/me")
def get_current_user(token: str):
    """JWT 토큰으로 현재 유저 정보 조회."""
    service = AuthService()
    user = service.verify_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="유효하지 않은 토큰입니다.")
    return user
