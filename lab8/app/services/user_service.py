import logging
from fastapi import status

from app.exceptions import DomainError
from app.models import UserModel
from app.repositories.user_repository import UserRepository
from app.schemas import UserCreate, UserUpdate
from app.security import hash_password

logger = logging.getLogger("lab7.service")


class UserService:
    def __init__(self, repo: UserRepository):
        self.repo = repo

    def _get_existing_user(self, user_id: int, for_update: bool = False) -> UserModel:
        if user_id <= 0:
            raise DomainError(
                status_code=status.HTTP_400_BAD_REQUEST,
                error_code="INVALID_USER_ID",
                message="ID пользователя должен быть положительным целым числом",
            )
        user = self.repo.get_by_id(user_id, for_update=for_update)
        if not user:
            raise DomainError(
                status_code=status.HTTP_404_NOT_FOUND,
                error_code="USER_NOT_FOUND",
                message=f"Пользователь с id={user_id} не найден",
            )
        return user

    def _ensure_unique_email(self, email: str, exclude_user_id: int | None = None) -> None:
        existing = self.repo.get_by_email(email)
        if existing and existing.id != exclude_user_id:
            raise DomainError(
                status_code=status.HTTP_409_CONFLICT,
                error_code="EMAIL_ALREADY_EXISTS",
                message=f"Пользователь с email '{email}' уже зарегистрирован",
            )

    def create_user(self, payload: UserCreate) -> UserModel:
        self._ensure_unique_email(str(payload.email))
        user = self.repo.create(
            name=payload.name,
            email=str(payload.email),
            age=payload.age,
            is_active=payload.is_active,
            role="user",
            password_hash=hash_password(payload.password),
        )
        logger.info("Created user id=%s email=%s", user.id, user.email)
        return user

    def list_users(
        self,
        is_active: bool | None = None,
        min_age: int | None = None,
    ) -> list[UserModel]:
        return self.repo.list_users(is_active=is_active, min_age=min_age)

    def get_user(self, user_id: int) -> UserModel:
        return self._get_existing_user(user_id, for_update=False)

    def update_user(self, user_id: int, payload: UserUpdate) -> UserModel:
        current = self._get_existing_user(user_id, for_update=True)

        if not current.is_active and not payload.is_active:
            raise DomainError(
                status_code=status.HTTP_400_BAD_REQUEST,
                error_code="INACTIVE_USER_READONLY",
                message="Нельзя изменить данные неактивного пользователя. Сначала задайте is_active=true",
            )

        self._ensure_unique_email(str(payload.email), exclude_user_id=user_id)

        updated = self.repo.update(
            user=current,
            name=payload.name,
            email=str(payload.email),
            age=payload.age,
            is_active=payload.is_active,
            expected_version=payload.version,
        )
        logger.info("Updated user id=%s", user_id)
        return updated

    def delete_user(self, user_id: int) -> None:
        target = self._get_existing_user(user_id, for_update=True)

        if target.is_active and self.repo.count_active() == 1:
            raise DomainError(
                status_code=status.HTTP_409_CONFLICT,
                error_code="LAST_ACTIVE_USER",
                message="Нельзя удалить последнего активного пользователя в системе",
            )

        self.repo.delete(target)
        logger.info("Deleted user id=%s", user_id)
