from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import HTTPException, RequestValidationError
from module.utils.log import setup_logger
logger = setup_logger(__name__)

async def http_exception_handler(request: Request, exc: HTTPException | Exception):
    print("\n===== EXCEPTION CAUGHT =====")
    logger.exception(f"Path     : {request.url.path}")
    logger.exception(f"Method   : {request.method}")
    logger.exception(f"Exception: {exc}")
    logger.exception("================================\n")
    logger.exception(f"Exception: {exc}")
    if isinstance(exc, HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "status_code": exc.status_code,
                "is_successful": False,
                "data": exc.detail
            }
        )

    if isinstance(exc, RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={
                "status_code": 422,
                "is_successful": False,
                "data": exc.errors()
            }
        )
        
    return JSONResponse(
        status_code=500,
        content={
            "status_code": 500,
            "is_successful": False,
            "data": "Internal server error"
        }
    )
