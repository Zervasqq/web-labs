import logging
import sys
import uuid
import time
from contextlib import asynccontextmanager


from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db import Base, engine
from app.exceptions import DomainError
from app.handlers.auth_handler import router as auth_router
from app.handlers.profile_handler import router as profile_router
from app.handlers.user_handler import router as users_router


logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("lab6.main")


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("Ensuring database tables exist...")
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.app_name,
    description="JWT-аутентификация, миграции Alembic, параметризованные запросы и профили пользователей",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)


def _build_error_response(
    request: Request,
    status_code: int,
    error_code: str,
    message: str,
    details: list[dict] | None = None,
) -> JSONResponse:
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": error_code,
                "message": message,
                "details": details or [],
                "request_id": request_id,
                "path": request.url.path,
            }
        },
    )


@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    started_at = time.perf_counter()
    request.state.request_id = str(uuid.uuid4())
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - started_at) * 1000.0
    response.headers["X-Request-ID"] = request.state.request_id
    response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
    if elapsed_ms >= settings.slow_query_threshold_ms:
        logger.warning(
            "SLOW REQUEST [%s %s] took %.2f ms (threshold=%.2f ms, request_id=%s)",
            request.method,
            request.url.path,
            elapsed_ms,
            settings.slow_query_threshold_ms,
            request.state.request_id,
        )
    return response


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError):
    logger.warning("DomainError [%s] on %s %s: %s", exc.error_code, request.method, request.url.path, exc.message)
    return _build_error_response(request, exc.status_code, exc.error_code, exc.message, exc.details)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logger.warning("HTTPException [%s] on %s %s: %s", exc.status_code, request.method, request.url.path, exc.detail)
    return _build_error_response(request, exc.status_code, f"HTTP_{exc.status_code}", str(exc.detail))


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    formatted_details = [
        {
            "field": ".".join(str(part) for part in err.get("loc", []) if part != "body"),
            "issue": err.get("msg", "Некорректное значение"),
            "type": err.get("type", "validation_error"),
        }
        for err in exc.errors()
    ]
    return _build_error_response(
        request,
        status.HTTP_422_UNPROCESSABLE_ENTITY,
        "VALIDATION_ERROR",
        "Ошибка валидации входных данных",
        formatted_details,
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled 500 error on %s %s: %s", request.method, request.url.path, exc)
    return _build_error_response(
        request,
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "INTERNAL_SERVER_ERROR",
        "Внутренняя ошибка сервера. Попробуйте позже",
    )


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}


app.include_router(auth_router)
app.include_router(profile_router)
app.include_router(users_router)
