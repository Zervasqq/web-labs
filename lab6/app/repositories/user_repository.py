from datetime import datetime, timezone
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models import UserModel, UserProfileModel


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: int) -> UserModel | None:
        return self.db.get(UserModel, user_id)

    def get_by_email(self, email: str) -> UserModel | None:
        stmt = select(UserModel).where(UserModel.email == email.lower())
        return self.db.scalar(stmt)

    def list_users(
        self,
        is_active: bool | None = None,
        min_age: int | None = None,
    ) -> list[UserModel]:
        stmt = select(UserModel).order_by(UserModel.id)
        if is_active is not None:
            stmt = stmt.where(UserModel.is_active == is_active)
        if min_age is not None:
            stmt = stmt.where(UserModel.age >= min_age)
        return list(self.db.scalars(stmt).all())

    def count_active(self) -> int:
        # Явно параметризованный запрос через bindparams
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
        user = UserModel(
            name=name,
            email=email.lower(),
            age=age,
            is_active=is_active,
            role=role,
            password_hash=password_hash,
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

    def update(
        self,
        user: UserModel,
        name: str,
        email: str,
        age: int,
        is_active: bool,
    ) -> UserModel:
        user.name = name
        user.email = email.lower()
        user.age = age
        user.is_active = is_active
        self.db.commit()
        self.db.refresh(user)
        return user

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
    ) -> tuple[UserModel, UserProfileModel]:
        profile = self.get_or_create_profile(user)
        user.name = name
        user.age = age
        profile.bio = bio
        profile.city = city
        profile.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(user)
        self.db.refresh(profile)
        return user, profile

    def delete(self, user: UserModel) -> None:
        self.db.delete(user)
        self.db.commit()
