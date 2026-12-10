import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.core.errors import AppError

logger = logging.getLogger("oliver")


async def app_error(request: Request, error: AppError):
    return JSONResponse(
        status_code=error.status,
        content={
            "code": error.code,
            "message": error.message,
            "retryable": error.retryable,
            "run_id": error.run_id,
            "request_id": request.state.request_id,
        },
    )


async def validation_error(request: Request, error: RequestValidationError):
    # Validation errors normally echo rejected inputs, including an API key. Strip them.
    return JSONResponse(
        status_code=422,
        content={
            "code": "VALIDATION_ERROR",
            "message": "Invalid input. Please check the indicated fields.",
            "fields": [".".join(str(part) for part in issue["loc"]) for issue in error.errors()],
        },
    )


async def database_error(request: Request, error: SQLAlchemyError):
    logger.error("database_operation_failed request_id=%s", request.state.request_id)
    return JSONResponse(
        status_code=503,
        content={
            "code": "STORAGE_UNAVAILABLE",
            "message": "Database operation failed. Results were not confirmed saved; check the connection and migrations.",
            "retryable": True,
            "request_id": request.state.request_id,
        },
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error)
    app.add_exception_handler(RequestValidationError, validation_error)
    app.add_exception_handler(SQLAlchemyError, database_error)
