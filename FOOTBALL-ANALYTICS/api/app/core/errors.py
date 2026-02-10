from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from api.app.core.logging import logger


class AppError(Exception):
    def __init__(self, message: str, status_code: int = 500, detail: str | None = None):
        self.message = message
        self.status_code = status_code
        self.detail = detail
        super().__init__(message)


class NotFoundError(AppError):
    def __init__(self, resource: str, resource_id: str):
        super().__init__(
            message=f"{resource} not found: {resource_id}",
            status_code=404,
        )


class ValidationError(AppError):
    def __init__(self, message: str):
        super().__init__(message=message, status_code=422)


class IngestionError(AppError):
    def __init__(self, message: str, detail: str | None = None):
        super().__init__(message=message, status_code=502, detail=detail)


class TrainingError(AppError):
    def __init__(self, message: str, detail: str | None = None):
        super().__init__(message=message, status_code=500, detail=detail)


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    logger.error(f"AppError: {exc.message}", extra={"status": exc.status_code, "path": request.url.path})
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.message, "detail": exc.detail},
    )


async def generic_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception(f"Unhandled error: {exc}", extra={"path": request.url.path})
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error"},
    )
