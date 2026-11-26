from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, EmailStr, Field

app = FastAPI(
    title="Lab 2 — Users CRUD REST API",
    description="REST API для CRUD операций над сущностью User с OpenAPI спецификацией",
    version="1.0.0",
)


class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=80, examples=["Анна Смирнова"])
    email: EmailStr = Field(..., examples=["anna@example.com"])
    age: int = Field(..., ge=0, le=130, examples=[21])
    is_active: bool = Field(default=True, examples=[True])


class UserUpdate(BaseModel):
    name: str = Field(..., min_length=2, max_length=80, examples=["Анна Иванова"])
    email: EmailStr = Field(..., examples=["anna.new@example.com"])
    age: int = Field(..., ge=0, le=130, examples=[22])
    is_active: bool = Field(..., examples=[True])


class UserResponse(BaseModel):
    id: int = Field(..., examples=[1])
    name: str = Field(..., examples=["Анна Смирнова"])
    email: EmailStr = Field(..., examples=["anna@example.com"])
    age: int = Field(..., examples=[21])
    is_active: bool = Field(..., examples=[True])


# Временное хранилище в памяти для Lab 2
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


def _find_user_or_404(user_id: int) -> UserResponse:
    user = users_db.get(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с id={user_id} не найден",
        )
    return user


def _check_email_unique(email: str, exclude_user_id: int | None = None) -> None:
    for uid, existing in users_db.items():
        if existing.email.lower() == email.lower() and uid != exclude_user_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Пользователь с email '{email}' уже существует",
            )


@app.post(
    "/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создать пользователя",
)
def create_user(payload: UserCreate) -> UserResponse:
    global next_user_id
    _check_email_unique(str(payload.email))

    new_user = UserResponse(
        id=next_user_id,
        name=payload.name,
        email=payload.email,
        age=payload.age,
        is_active=payload.is_active,
    )
    users_db[next_user_id] = new_user
    next_user_id += 1
    return new_user


@app.get(
    "/users",
    response_model=list[UserResponse],
    status_code=status.HTTP_200_OK,
    summary="Получить список пользователей",
)
def list_users(
    is_active: bool | None = Query(default=None, description="Фильтр по активности"),
    search: str | None = Query(default=None, description="Поиск по имени или email"),
) -> list[UserResponse]:
    result = list(users_db.values())

    if is_active is not None:
        result = [u for u in result if u.is_active == is_active]

    if search:
        needle = search.strip().lower()
        result = [
            u
            for u in result
            if needle in u.name.lower() or needle in u.email.lower()
        ]

    return result


@app.get(
    "/users/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Получить пользователя по ID",
)
def get_user(user_id: int) -> UserResponse:
    return _find_user_or_404(user_id)


@app.put(
    "/users/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Обновить пользователя (PUT)",
)
def update_user(user_id: int, payload: UserUpdate) -> UserResponse:
    _find_user_or_404(user_id)
    _check_email_unique(str(payload.email), exclude_user_id=user_id)

    updated_user = UserResponse(
        id=user_id,
        name=payload.name,
        email=payload.email,
        age=payload.age,
        is_active=payload.is_active,
    )
    users_db[user_id] = updated_user
    return updated_user


@app.delete(
    "/users/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить пользователя",
)
def delete_user(user_id: int) -> None:
    _find_user_or_404(user_id)
    del users_db[user_id]
