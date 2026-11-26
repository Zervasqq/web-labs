from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import UserModel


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
        stmt = select(UserModel).where(UserModel.is_active.is_(True))
        return len(list(self.db.scalars(stmt).all()))

    def create(self, name: str, email: str, age: int, is_active: bool) -> UserModel:
        user = UserModel(
            name=name,
            email=email.lower(),
            age=age,
            is_active=is_active,
        )
        self.db.add(user)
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

    def delete(self, user: UserModel) -> None:
        self.db.delete(user)
        self.db.commit()
