import uuid

from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.config import get_settings


async def local_boundary(request: Request, call_next):
    request.state.request_id = str(uuid.uuid4())
    if request.method in ("POST", "PATCH", "PUT", "DELETE"):
        origin = request.headers.get("origin")
        if origin and origin not in get_settings().frontend_origins:
            return JSONResponse(
                status_code=403,
                content={
                    "code": "ORIGIN_REJECTED",
                    "message": "This request origin is not trusted.",
                },
            )
        body = await request.body()
        if len(body) > 65536:
            return JSONResponse(
                status_code=413,
                content={"code": "BODY_TOO_LARGE", "message": "The request body is too large."},
            )
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    response.headers["Cache-Control"] = "no-store"
    return response
