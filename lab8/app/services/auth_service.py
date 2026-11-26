import logging
from fastapi import status
import jwt

from app.exceptions import DomainError
from app.models import UserModel, UserProfileModel
from app.repositories.user_repository import UserRepository
from app.schemas import LoginRequest, ProfileUpdateRequest, RegisterRequest
from app.security import create_access_token, decode_access_token, hash_password, verify_password

logger = logging.getLogger("lab7.auth")


class AuthService:
    def __init__(self, repo: UserRepository):
        self.repo = repo

    def register(self, payload: RegisterRequest) -> UserModel:
        existing = self.repo.get_by_email(str(payload.email))
        if existing:
            raise DomainError(
                status_code=status.HTTP_409_CONFLICT,
                error_code="EMAIL_ALREADY_EXISTS",
                message=f"Пользователь с email '{payload.email}' уже зарегистрирован",
            )

        user = self.repo.create(
            name=payload.name,
            email=str(payload.email),
            age=payload.age,
            is_active=True,
            role="user",
            password_hash=hash_password(payload.password),
        )
        logger.info("Registered new user id=%s email=%s", user.id, user.email)
        return user

    def login(self, payload: LoginRequest) -> str:
        user = self.repo.get_by_email(str(payload.email))
        if not user or not verify_password(payload.password, user.password_hash):
            raise DomainError(
                status_code=status.HTTP_401_UNAUTHORIZED,
                error_code="INVALID_CREDENTIALS",
                message="Неверный email или пароль",
            )

        if not user.is_active:
            raise DomainError(
                status_code=status.HTTP_403_FORBIDDEN,
                error_code="USER_INACTIVE",
                message="Учётная запись неактивна",
            )

        logger.info("User logged in id=%s", user.id)
        return create_access_token(user_id=user.id, email=user.email, role=user.role)

    def get_current_user(self, token: str) -> UserModel:
        try:
            claims = decode_access_token(token)
            user_id = int(claims["sub"])
        except (jwt.PyJWTError, KeyError, ValueError, TypeError) as exc:
            raise DomainError(
                status_code=status.HTTP_401_UNAUTHORIZED,
                error_code="INVALID_TOKEN",
                message="Недействительный или просроченный токен",
            ) from exc

        user = self.repo.get_by_id(user_id)
        if not user or not user.is_active:
            raise DomainError(
                status_code=status.HTTP_401_UNAUTHORIZED,
                error_code="UNAUTHORIZED_USER",
                message="Пользователь не найден или деактивирован",
            )
        return user

    def get_profile(self, current_user: UserModel) -> tuple[UserModel, UserProfileModel]:
        profile = self.repo.get_or_create_profile(current_user)
        return current_user, profile

    def update_profile(
        self,
        current_user: UserModel,
        payload: ProfileUpdateRequest,
    ) -> tuple[UserModel, UserProfileModel]:
        return self.repo.update_profile(
            user=current_user,
            name=payload.name,
            age=payload.age,
            bio=payload.bio,
            city=payload.city,
            expected_version=payload.version,
        )
