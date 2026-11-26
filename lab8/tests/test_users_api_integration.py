from fastapi.testclient import TestClient


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_crud_lifecycle_and_filters(client: TestClient) -> None:
    # 1. Создание двух пользователей (включая граничный возраст 14)
    u1 = client.post(
        "/users",
        json={"name": "Анна Смирнова", "email": "anna@example.com", "age": 14, "is_active": True},
    )
    assert u1.status_code == 201
    created_1 = u1.json()
    assert created_1["age"] == 14
    assert created_1["email"] == "anna@example.com"

    u2 = client.post(
        "/users",
        json={"name": "Пётр Иванов", "email": "petr@example.com", "age": 30, "is_active": False},
    )
    assert u2.status_code == 201
    created_2 = u2.json()

    # 2. Получение списка и проверка фильтрации
    all_users = client.get("/users")
    assert all_users.status_code == 200
    assert len(all_users.json()) == 2

    active_only = client.get("/users", params={"is_active": True, "min_age": 14})
    assert active_only.status_code == 200
    assert len(active_only.json()) == 1
    assert active_only.json()[0]["id"] == created_1["id"]

    # 3. Получение по ID
    one_user = client.get(f"/users/{created_1['id']}")
    assert one_user.status_code == 200
    assert one_user.json()["name"] == "Анна Смирнова"

    # 4. Обновление по PUT
    updated = client.put(
        f"/users/{created_1['id']}",
        json={"name": "Анна К.", "email": "anna.k@example.com", "age": 120, "is_active": True},
    )
    assert updated.status_code == 200
    assert updated.json()["age"] == 120

    # 5. Удаление второго пользователя (первый остаётся единственным активным)
    deleted = client.delete(f"/users/{created_2['id']}")
    assert deleted.status_code == 204
    assert deleted.content == b""

    after_delete = client.get(f"/users/{created_2['id']}")
    assert after_delete.status_code == 404


def test_validation_error_on_invalid_age_and_name(client: TestClient) -> None:
    bad_age = client.post(
        "/users",
        json={"name": "Мария", "email": "maria@example.com", "age": 10, "is_active": True},
    )
    assert bad_age.status_code == 422
    body = bad_age.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert any(item["field"] == "age" for item in body["error"]["details"])

    bad_name = client.post(
        "/users",
        json={"name": "User123", "email": "user123@example.com", "age": 20, "is_active": True},
    )
    assert bad_name.status_code == 422


def test_duplicate_email_and_last_active_user_conflicts(client: TestClient) -> None:
    first = client.post(
        "/users",
        json={"name": "Елена", "email": "elena@example.com", "age": 25, "is_active": True},
    )
    assert first.status_code == 201
    user_id = first.json()["id"]

    dup = client.post(
        "/users",
        json={"name": "Елена Вторая", "email": "elena@example.com", "age": 26, "is_active": True},
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "EMAIL_ALREADY_EXISTS"

    last_active_del = client.delete(f"/users/{user_id}")
    assert last_active_del.status_code == 409
    assert last_active_del.json()["error"]["code"] == "LAST_ACTIVE_USER"
