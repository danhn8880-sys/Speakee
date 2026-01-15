from typing import Iterable
from fastapi import HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response, JSONResponse
from module.utils import jwttoken
from jose import JWTError
from module.utils.log import setup_logger

logger = setup_logger(__name__)


class AuthMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, exempt_paths: Iterable[str] | None = None):
        super().__init__(app)
        self.exempt_paths = set(exempt_paths or [])

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        path = request.url.path
        if path in self.exempt_paths:
            return await call_next(request)

        # Cho phép preflight CORS đi qua
        if request.method == "OPTIONS":
            return await call_next(request)

        # Ưu tiên lấy token từ cookie, fallback sang header Authorization
        cookie_token = (
            request.cookies.get("access_token")
            or request.cookies.get("Authorization")
            or request.cookies.get("jwt")
        )
        header_token = request.headers.get("Authorization")
        token = cookie_token or header_token
        if not token:
            logger.error("No token found")
            return JSONResponse(
                status_code=401,
                content={
                    "status_code": 401,
                    "is_successful": False,
                    "data": "Unauthorized",
                },
            )

        try:
            token_data = jwttoken.verify_token(token)
            request.state.auth_id = token_data.auth_id
        except JWTError:
            logger.error("Invalid token")
            return JSONResponse(
                status_code=401,
                content={
                    "status_code": 401,
                    "is_successful": False,
                    "data": "Unauthorized",
                },
            )

        return await call_next(request)
