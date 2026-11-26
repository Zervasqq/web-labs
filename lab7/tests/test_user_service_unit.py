from unittest.mock import MagicMock
import pytest

from app.exceptions import DomainError
from app.models import UserModel
from app.repositories.user_repository import UserRepository
from app.schemas import UserCreate, UserUpdate
from app.services.user_service import UserService


def _make_user(
    user_id: int = 1,
    name: str = "Иван Петров",
    email: str = "ivan@example.com",
    age: int = 20,
    is_active: bool = True,
) -> UserModel:
    return UserModel(id=user_id, name=name, email=email, age=age, is_active=is_active)


@pytest.fixture()
def repo_mock() -> MagicMock:
    return MagicMock(spec=UserRepository)


@pytest.fixture()
def service(repo_mock: MagicMock) -> UserService:
    return UserService(repo=repo_mock)


def test_create_user_success(service: UserService, repo_mock: MagicMock) -> None:
    repo_mock.get_by_email.return_value = None
    created_obj = _make_user(user_id=10, name="Мария Соколова", email="maria@example.com", age=20)
    repo_mock.create.return_value = created_obj

    payload = UserCreate(
        name="  Мария   Соколова  ",
        email="MARIA@example.com",
        age=20,
        is_active=True,
        password="StrongPass123",
    )
    result = service.create_user(payload)

    assert result.id == 10
    assert result.email == "maria@example.com"
    repo_mock.get_by_email.assert_called_once_with("maria@example.com")
    repo_mock.create.assert_called_once()

    call_kwargs = repo_mock.create.call_args.kwargs
    assert call_kwargs["name"] == "Мария Соколова"
    assert call_kwargs["email"] == "maria@example.com"
    assert call_kwargs["age"] == 20
    assert call_kwargs["is_active"] is True
    assert call_kwargs["role"] == "user"
    assert isinstance(call_kwargs["password_hash"], str)
    assert call_kwargs["password_hash"].startswith("$2b$")
    assert call_kwargs["password_hash"] != "StrongPass123"


def test_create_user_duplicate_email_raises_409(service: UserService, repo_mock: MagicMock) -> None:
    repo_mock.get_by_email.return_value = _make_user(user_id=1, email="ivan@example.com")

    payload = UserCreate(name="Дубль", email="ivan@example.com", age=25, is_active=True)

    with pytest.raises(DomainError) as exc_info:
        service.create_user(payload)

    assert exc_info.value.status_code == 409
    assert exc_info.value.error_code == "EMAIL_ALREADY_EXISTS"
    repo_mock.create.assert_not_called()


def test_get_user_invalid_id_raises_400(service: UserService, repo_mock: MagicMock) -> None:
    with pytest.raises(DomainError) as exc_info:
        service.get_user(0)

    assert exc_info.value.status_code == 400
    assert exc_info.value.error_code == "INVALID_USER_ID"
    repo_mock.get_by_id.assert_not_called()


def test_get_user_not_found_raises_404(service: UserService, repo_mock: MagicMock) -> None:
    repo_mock.get_by_id.return_value = None

    with pytest.raises(DomainError) as exc_info:
        service.get_user(999)

    assert exc_info.value.status_code == 404
    assert exc_info.value.error_code == "USER_NOT_FOUND"


def test_update_inactive_user_without_activation_raises_400(
    service: UserService, repo_mock: MagicMock
) -> None:
    inactive_user = _make_user(user_id=2, is_active=False)
    repo_mock.get_by_id.return_value = inactive_user

    payload = UserUpdate(
        name="Новое Имя",
        email="new@example.com",
        age=22,
        is_active=False,
    )

    with pytest.raises(DomainError) as exc_info:
        service.update_user(2, payload)

    assert exc_info.value.status_code == 400
    assert exc_info.value.error_code == "INACTIVE_USER_READONLY"
    repo_mock.update.assert_not_called()


def test_delete_last_active_user_raises_409(service: UserService, repo_mock: MagicMock) -> None:
    active_user = _make_user(user_id=1, is_active=True)
    repo_mock.get_by_id.return_value = active_user
    repo_mock.count_active.return_value = 1

    with pytest.raises(DomainError) as exc_info:
        service.delete_user(1)

    assert exc_info.value.status_code == 409
    assert exc_info.value.error_code == "LAST_ACTIVE_USER"
    repo_mock.delete.assert_not_called()


def test_delete_user_when_multiple_active_succeeds(
    service: UserService, repo_mock: MagicMock
) -> None:
    user_to_delete = _make_user(user_id=2, is_active=True)
    repo_mock.get_by_id.return_value = user_to_delete
    repo_mock.count_active.return_value = 2

    service.delete_user(2)

    repo_mock.delete.assert_called_once_with(user_to_delete)
