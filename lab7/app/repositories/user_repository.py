from datetime import datetime, timezone
from fastapi import status
from sqlalchemy import select, text
from sqlalchemy.orm import Session, selectinload

from app.exceptions import DomainError
from app.models import UserModel, UserProfileModel


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: int, for_update: bool = False) -> UserModel | None:
        stmt = select(UserModel).options(selectinload(UserModel.profile)).where(UserModel.id == user_id)
        if for_update and self.db.bind is not None and self.db.bind.dialect.name != "sqlite":
            stmt = stmt.with_for_update()
        return self.db.scalar(stmt)

    def get_by_email(self, email: str) -> UserModel | None:
        stmt = select(UserModel).where(UserModel.email == email.lower())
        return self.db.scalar(stmt)

    def list_users(
        self,
        is_active: bool | None = None,
        min_age: int | None = None,
    ) -> list[UserModel]:
        # selectinload устраняет N+1 при обращении к user.profile
        stmt = select(UserModel).options(selectinload(UserModel.profile)).order_by(UserModel.id)
        if is_active is not None:
            stmt = stmt.where(UserModel.is_active == is_active)
        if min_age is not None:
            stmt = stmt.where(UserModel.age >= min_age)
        return list(self.db.scalars(stmt).all())

    def count_active(self) -> int:
        stmt = text(
            "SELECT COUNT(*) FROM users WHERE is_active = :is_active"
        ).bindparams(is_active=True)
        count = self.db.execute(stmt).scalar_one()
        return int(count)

    def create(
        self,
        name: str,
        email: str,
        age: int,
        is_active: bool = True,
        role: str = "user",
        password_hash: str = "",
    ) -> UserModel:
        try:
            with self.db.begin_nested():
                user = UserModel(
                    name=name,
                    email=email.lower(),
                    age=age,
                    is_active=is_active,
                    role=role,
                    password_hash=password_hash,
                    version=1,
                )
                profile = UserProfileModel(
                    bio="",
                    city="",
                    updated_at=datetime.now(timezone.utc),
                    user=user,
                )
                self.db.add(user)
                self.db.add(profile)
            self.db.commit()
            self.db.refresh(user)
            return user
        except Exception:
            self.db.rollback()
            raise

    def update(
        self,
        user: UserModel,
        name: str,
        email: str,
        age: int,
        is_active: bool,
        expected_version: int | None = None,
    ) -> UserModel:
        if expected_version is not None and user.version != expected_version:
            raise DomainError(
                status_code=status.HTTP_409_CONFLICT,
                error_code="VERSION_CONFLICT",
                message=(
                    f"Конфликт версий при обновлении пользователя: ожидалась версия "
                    f"{expected_version}, текущая {user.version}"
                ),
            )
        try:
            with self.db.begin_nested():
                user.name = name
                user.email = email.lower()
                user.age = age
                user.is_active = is_active
                user.version += 1
            self.db.commit()
            self.db.refresh(user)
            return user
        except Exception:
            self.db.rollback()
            raise

    def get_or_create_profile(self, user: UserModel) -> UserProfileModel:
        if user.profile is not None:
            return user.profile
        profile = UserProfileModel(
            user_id=user.id,
            bio="",
            city="",
            updated_at=datetime.now(timezone.utc),
        )
        self.db.add(profile)
        self.db.commit()
        self.db.refresh(profile)
        return profile

    def update_profile(
        self,
        user: UserModel,
        name: str,
        age: int,
        bio: str,
        city: str,
        expected_version: int | None = None,
    ) -> tuple[UserModel, UserProfileModel]:
        if expected_version is not None and user.version != expected_version:
            raise DomainError(
                status_code=status.HTTP_409_CONFLICT,
                error_code="VERSION_CONFLICT",
                message=(
                    f"Конфликт версий при обновлении профиля: ожидалась версия "
                    f"{expected_version}, текущая {user.version}"
                ),
            )
        try:
            with self.db.begin_nested():
                profile = self.get_or_create_profile(user)
                user.name = name
                user.age = age
                user.version += 1
                profile.bio = bio
                profile.city = city
                profile.updated_at = datetime.now(timezone.utc)
            self.db.commit()
            self.db.refresh(user)
            self.db.refresh(profile)
            return user, profile
        except Exception:
            self.db.rollback()
            raise

    def delete(self, user: UserModel) -> None:
        try:
            with self.db.begin_nested():
                self.db.delete(user)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
