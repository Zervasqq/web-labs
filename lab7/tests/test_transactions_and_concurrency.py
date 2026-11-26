from fastapi.testclient import TestClient


def test_optimistic_lock_version_conflict_on_user_update(client: TestClient) -> None:
    created = client.post(
        "/users",
        json={"name": "Иван Петров", "email": "ivan@example.com", "age": 22, "is_active": True},
    )
    assert created.status_code == 201
    user_id = created.json()["id"]
    assert created.json()["version"] == 1

    # Первое обновление с версией 1 проходит и повышает version до 2
    first_update = client.put(
        f"/users/{user_id}",
        json={
            "name": "Иван Обновлённый",
            "email": "ivan@example.com",
            "age": 23,
            "is_active": True,
            "version": 1,
        },
    )
    assert first_update.status_code == 200
    assert first_update.json()["version"] == 2

    # Второе обновление со старой версией 1 получает 409 VERSION_CONFLICT
    stale_update = client.put(
        f"/users/{user_id}",
        json={
            "name": "Конкурентное Изменение",
            "email": "ivan@example.com",
            "age": 24,
            "is_active": True,
            "version": 1,
        },
    )
    assert stale_update.status_code == 409
    assert stale_update.json()["error"]["code"] == "VERSION_CONFLICT"


def test_profile_version_conflict_and_timing_header(client: TestClient) -> None:
    client.post(
        "/auth/register",
        json={
            "name": "Ольга Морозова",
            "email": "olga@example.com",
            "age": 21,
            "password": "StrongPassword123",
        },
    )
    login = client.post(
        "/auth/login",
        json={"email": "olga@example.com", "password": "StrongPassword123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    me = client.get("/profile/me", headers=headers)
    assert me.status_code == 200
    assert "x-process-time-ms" in me.headers

    ok_put = client.put(
        "/profile/me",
        headers=headers,
        json={"name": "Ольга Новая", "age": 22, "bio": "Тест", "city": "Калининград", "version": 1},
    )
    assert ok_put.status_code == 200
    assert ok_put.json()["version"] == 2

    conflict_put = client.put(
        "/profile/me",
        headers=headers,
        json={"name": "Конфликт", "age": 23, "bio": "Тест 2", "city": "Питер", "version": 1},
    )
    assert conflict_put.status_code == 409
    assert conflict_put.json()["error"]["code"] == "VERSION_CONFLICT"
