from fastapi import Request
from fastapi.exceptions import HTTPException, RequestValidationError
from fastapi.responses import JSONResponse

from module.utils.log import Logger


async def http_exception_handler(request: Request, exc: HTTPException | Exception):
    if isinstance(exc, HTTPException):
        Logger.error("\n===== EXCEPTION CAUGHT =====")
        Logger.error(f"Path     : {request.url.path}")
        Logger.error(f"Method   : {request.method}")
        Logger.error(f"Exception: {exc}")
        Logger.error("================================\n")
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "status_code": exc.status_code,
                "is_successful": False,
                "data": exc.detail,
            },
        )

    if isinstance(exc, RequestValidationError):
        Logger.error("\n===== EXCEPTION CAUGHT =====")
        Logger.error(f"Path     : {request.url.path}")
        Logger.error(f"Method   : {request.method}")
        Logger.error(f"Exception: {exc}")
        Logger.error("================================\n")
        return JSONResponse(
            status_code=422,
            content={"status_code": 422, "is_successful": False, "data": exc.errors()},
        )

    Logger.exception("\n===== EXCEPTION CAUGHT =====")
    Logger.exception(f"Path     : {request.url.path}")
    Logger.exception(f"Method   : {request.method}")
    Logger.exception(f"Exception: {exc}")
    Logger.exception("================================\n")
    return JSONResponse(
        status_code=500,
        content={
            "status_code": 500,
            "is_successful": False,
            "data": "Internal server error",
        },
    )
