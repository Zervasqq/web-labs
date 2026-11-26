import logging
import sys
import uuid
from fastapi import FastAPI, HTTPException, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr, Field, field_validator

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("lab3.api")

app = FastAPI(
    title="Lab 3 — Validation & Error Handling API",
    description="Валидация входных данных, бизнес-правила, обработка 4xx/5xx и логирование",
    version="1.0.0",
)


class DomainError(Exception):
    def __init__(
        self,
        status_code: int,
        error_code: str,
        message: str,
        details: list[dict] | None = None,
    ):
        self.status_code = status_code
        self.error_code = error_code
        self.message = message
        self.details = details or []
        super().__init__(message)


class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=80, examples=["Мария Соколова"])
    email: EmailStr = Field(..., examples=["maria@example.com"])
    age: int = Field(..., ge=14, le=120, examples=[20])
    is_active: bool = Field(default=True, examples=[True])

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Имя должно содержать минимум 2 символа без учёта пробелов")
        if any(ch.isdigit() for ch in cleaned):
            raise ValueError("Имя не должно содержать цифр")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class UserUpdate(BaseModel):
    name: str = Field(..., min_length=2, max_length=80, examples=["Мария Волкова"])
    email: EmailStr = Field(..., examples=["maria.volkova@example.com"])
    age: int = Field(..., ge=14, le=120, examples=[21])
    is_active: bool = Field(..., examples=[True])

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Имя должно содержать минимум 2 символа без учёта пробелов")
        if any(ch.isdigit() for ch in cleaned):
            raise ValueError("Имя не должно содержать цифр")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    age: int
    is_active: bool


users_db: dict[int, UserResponse] = {
    1: UserResponse(
        id=1,
        name="Иван Петров",
        email="ivan@example.com",
        age=20,
        is_active=True,
    )
}
next_user_id = 2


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
    request.state.request_id = str(uuid.uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    return response


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError):
    logger.warning(
        "DomainError [%s] on %s %s: %s",
        exc.error_code,
        request.method,
        request.url.path,
        exc.message,
    )
    return _build_error_response(
        request=request,
        status_code=exc.status_code,
        error_code=exc.error_code,
        message=exc.message,
        details=exc.details,
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logger.warning(
        "HTTPException [%s] on %s %s: %s",
        exc.status_code,
        request.method,
        request.url.path,
        exc.detail,
    )
    return _build_error_response(
        request=request,
        status_code=exc.status_code,
        error_code=f"HTTP_{exc.status_code}",
        message=str(exc.detail),
    )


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
    logger.info(
        "ValidationError on %s %s: %s",
        request.method,
        request.url.path,
        formatted_details,
    )
    return _build_error_response(
        request=request,
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        error_code="VALIDATION_ERROR",
        message="Ошибка валидации входных данных",
        details=formatted_details,
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception(
        "Unhandled 500 error on %s %s: %s",
        request.method,
        request.url.path,
        exc,
    )
    return _build_error_response(
        request=request,
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_code="INTERNAL_SERVER_ERROR",
        message="Внутренняя ошибка сервера. Попробуйте позже",
    )


def _get_user_or_404(user_id: int) -> UserResponse:
    if user_id <= 0:
        raise DomainError(
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="INVALID_USER_ID",
            message="ID пользователя должен быть положительным целым числом",
        )
    user = users_db.get(user_id)
    if not user:
        raise DomainError(
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="USER_NOT_FOUND",
            message=f"Пользователь с id={user_id} не найден",
        )
    return user


def _ensure_unique_email(email: str, exclude_user_id: int | None = None) -> None:
    for uid, user in users_db.items():
        if user.email.lower() == email.lower() and uid != exclude_user_id:
            raise DomainError(
                status_code=status.HTTP_409_CONFLICT,
                error_code="EMAIL_ALREADY_EXISTS",
                message=f"Пользователь с email '{email}' уже зарегистрирован",
            )


@app.post(
    "/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создать пользователя с проверкой правил",
)
def create_user(payload: UserCreate) -> UserResponse:
    global next_user_id
    _ensure_unique_email(str(payload.email))

    user = UserResponse(
        id=next_user_id,
        name=payload.name,
        email=payload.email,
        age=payload.age,
        is_active=payload.is_active,
    )
    users_db[next_user_id] = user
    next_user_id += 1
    logger.info("Created user id=%s email=%s", user.id, user.email)
    return user


@app.get(
    "/users",
    response_model=list[UserResponse],
    status_code=status.HTTP_200_OK,
    summary="Список пользователей с фильтрацией",
)
def list_users(
    is_active: bool | None = Query(default=None),
    min_age: int | None = Query(default=None, ge=14, le=120),
) -> list[UserResponse]:
    items = list(users_db.values())
    if is_active is not None:
        items = [u for u in items if u.is_active == is_active]
    if min_age is not None:
        items = [u for u in items if u.age >= min_age]
    return items


@app.get(
    "/users/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Получить пользователя по ID",
)
def get_user(user_id: int) -> UserResponse:
    return _get_user_or_404(user_id)


@app.put(
    "/users/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Обновить пользователя (с бизнес-правилами)",
)
def update_user(user_id: int, payload: UserUpdate) -> UserResponse:
    current = _get_user_or_404(user_id)

    # Бизнес-правило: нельзя редактировать неактивный аккаунт, пока он не активирован
    if not current.is_active and not payload.is_active:
        raise DomainError(
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="INACTIVE_USER_READONLY",
            message="Нельзя изменить данные неактивного пользователя. Сначала задайте is_active=true",
        )

    _ensure_unique_email(str(payload.email), exclude_user_id=user_id)

    updated = UserResponse(
        id=user_id,
        name=payload.name,
        email=payload.email,
        age=payload.age,
        is_active=payload.is_active,
    )
    users_db[user_id] = updated
    logger.info("Updated user id=%s", user_id)
    return updated


@app.delete(
    "/users/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить пользователя",
)
def delete_user(user_id: int) -> None:
    target = _get_user_or_404(user_id)

    active_users = [u for u in users_db.values() if u.is_active]
    if target.is_active and len(active_users) == 1:
        raise DomainError(
            status_code=status.HTTP_409_CONFLICT,
            error_code="LAST_ACTIVE_USER",
            message="Нельзя удалить последнего активного пользователя в системе",
        )

    del users_db[user_id]
    logger.info("Deleted user id=%s", user_id)


@app.get(
    "/debug/boom",
    summary="Тест обработки ошибки 500 и логирования",
)
def trigger_server_error():
    raise RuntimeError("Симуляция сбоя сервиса для проверки обработки 5xx")
