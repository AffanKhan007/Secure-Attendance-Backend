from uuid import uuid4

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.core.observability import bind_request_id


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", str(uuid4()))
        request.state.request_id = request_id
        reset = bind_request_id(request_id)
        try:
            response = await call_next(request)
        finally:
            reset()
        response.headers["X-Request-ID"] = request_id
        return response
