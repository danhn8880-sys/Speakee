import json
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from module.utils.log import setup_logger
from module.utils.sanitize import sanitize_dict

app_logger = setup_logger(__name__)
error_logger = setup_logger(__name__)


class AdvancedLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):

        # ---- LOG REQUEST ----
        try:
            # Check if this is a multipart request (file upload)
            content_type = request.headers.get("content-type", "")
            is_multipart = "multipart/form-data" in content_type

            if is_multipart:
                # Don't try to decode binary file data
                parsed_body = "[multipart/form-data - file upload]"
            else:
                body_bytes = await request.body()
                body_str = body_bytes.decode() if body_bytes else None

                # Sanitize body
                parsed_body = None
                if body_str:
                    try:
                        parsed_body = json.loads(body_str)
                        parsed_body = sanitize_dict(parsed_body)
                    except:
                        parsed_body = body_str

            # Sanitize headers
            clean_headers = sanitize_dict(dict(request.headers))

            app_logger.info(
                f"""
==== [REQUEST] =================================
IP        : {request.client.host}
METHOD    : {request.method}
URL       : {request.url}
QUERY     : {dict(request.query_params)}
HEADERS   : {clean_headers}
BODY      : {parsed_body}
================================================
"""
            )

        except Exception as e:
            error_logger.error(f"Request logging error: {e}")

        # ---- PROCESS REQUEST ----
        response = await call_next(request)

        # ---- LOG RESPONSE ----
        try:
            response_body = b"".join([chunk async for chunk in response.body_iterator])

            # parse json
            try:
                parsed = json.loads(response_body)
                # sanitize response if contains sensitive data
                if isinstance(parsed, dict):
                    parsed = sanitize_dict(parsed)
            except:
                parsed = response_body.decode(errors="ignore") or None

            app_logger.info(
                f"""
==== [RESPONSE] ================================
STATUS    : {response.status_code}
BODY      : {parsed}
===============================================
"""
            )

            return Response(
                content=response_body,
                status_code=response.status_code,
                headers=dict(response.headers),
                media_type=response.media_type,
            )

        except Exception as e:
            error_logger.error(f"Response logging error: {e}")
            return response
