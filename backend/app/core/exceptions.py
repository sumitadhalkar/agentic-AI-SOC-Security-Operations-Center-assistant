"""
File: app/core/exceptions.py
Purpose: Domain-specific exceptions and a single FastAPI exception handler
registration point, so error responses are consistent and never leak
internals (stack traces, secrets) to API clients.
"""
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class SOCPlatformError(Exception):
    """Base class for all expected, handled application errors."""

    status_code = status.HTTP_400_BAD_REQUEST

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class NotFoundError(SOCPlatformError):
    status_code = status.HTTP_404_NOT_FOUND


class AuthenticationError(SOCPlatformError):
    status_code = status.HTTP_401_UNAUTHORIZED


class AuthorizationError(SOCPlatformError):
    status_code = status.HTTP_403_FORBIDDEN


class PromptInjectionDetected(SOCPlatformError):
    """Raised when the security layer blocks a suspicious LLM input/output."""

    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY


class UnsafeToolCallError(SOCPlatformError):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(SOCPlatformError)
    async def handle_platform_error(request: Request, exc: SOCPlatformError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        # Never leak internal exception details to the client.
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error. The incident has been logged."},
        )
