from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppException(Exception):
    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: dict | None = None,
    ):
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or {}
        super().__init__(message)


class NotFoundError(AppException):
    def __init__(self, resource: str, identifier: str | int | None = None):
        msg = f"{resource} not found"
        if identifier is not None:
            msg += f": {identifier}"
        super().__init__(status.HTTP_404_NOT_FOUND, "not_found", msg)


class ConflictError(AppException):
    def __init__(self, message: str, details: dict | None = None):
        super().__init__(status.HTTP_409_CONFLICT, "conflict", message, details)


class ValidationError(AppException):
    def __init__(self, message: str, details: dict | None = None):
        super().__init__(status.HTTP_400_BAD_REQUEST, "validation_error", message, details)


class UnauthorizedError(AppException):
    def __init__(self, message: str = "Authentication required"):
        super().__init__(status.HTTP_401_UNAUTHORIZED, "unauthorized", message)


class ForbiddenError(AppException):
    def __init__(self, message: str = "Insufficient permissions"):
        super().__init__(status.HTTP_403_FORBIDDEN, "forbidden", message)


class PaymentRequiredError(AppException):
    def __init__(self, message: str, details: dict | None = None):
        super().__init__(status.HTTP_402_PAYMENT_REQUIRED, "payment_failed", message, details)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppException)
    async def _app_exc(request: Request, exc: AppException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.code, "message": exc.message, "details": exc.details},
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_exc(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": "validation_error",
                "message": "Invalid request payload",
                "details": {"errors": exc.errors()},
            },
        )
