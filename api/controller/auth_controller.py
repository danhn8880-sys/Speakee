"""
Đây là file ....
"""
from fastapi import APIRouter, Response

from api.service import auth_service as auth_service
from api.schema.auth_schema import LoginResponse, RegisterRequest, RegisterResponse, LoginRequest
from api.schema.api_response_schema import MessageResponse
from fastapi.security import OAuth2PasswordBearer
from settings import settings

from module.utils.log import setup_logger
logger = setup_logger(__name__)

router = APIRouter(tags=['Authentication'])

@router.post('/login', response_model=MessageResponse[LoginResponse])
def login(request: LoginRequest, response: Response):
    result = auth_service.login(request)
    # Set JWT vào cookie HttpOnly để client tự động gửi kèm trong các request sau
    response.set_cookie(
        key="access_token",
        value=result["access_token"],
        httponly=True,
        samesite=settings.COOKIE_SAMESITE,
        secure=settings.COOKIE_SECURE,
        path=settings.COOKIE_PATH,
        domain=settings.COOKIE_DOMAIN,
    )
    response.set_cookie(
        key="refresh_token",
        value=result["refresh_token"],
        httponly=True,
        samesite=settings.COOKIE_SAMESITE,
        secure=settings.COOKIE_SECURE,
        path=settings.COOKIE_PATH,
        domain=settings.COOKIE_DOMAIN,
    )
    return MessageResponse[LoginResponse](
        status_code=200,
        is_successful=True,
        data=LoginResponse(**result)
    )


@router.post('/register', response_model=MessageResponse[RegisterResponse], status_code=201)
def register(request: RegisterRequest, response: Response):
    result = auth_service.register(request)
    # Tùy chọn: set cookie ngay khi đăng ký thành công
    response.set_cookie(
        key="access_token",
        value=result["access_token"],
        httponly=True,
        samesite=settings.COOKIE_SAMESITE,
        secure=settings.COOKIE_SECURE,
        path=settings.COOKIE_PATH,
        domain=settings.COOKIE_DOMAIN,
    )
    response.set_cookie(
        key="refresh_token",
        value=result["refresh_token"],
        httponly=True,
        samesite=settings.COOKIE_SAMESITE,
        secure=settings.COOKIE_SECURE,
        path=settings.COOKIE_PATH,
        domain=settings.COOKIE_DOMAIN,
    )
    return MessageResponse[RegisterResponse](
        status_code=201,
        is_successful=True,
        data=RegisterResponse(**result)
    )
    