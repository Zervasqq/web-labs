from fastapi.testclient import TestClient


def test_register_login_and_profile_lifecycle(client: TestClient) -> None:
    # 1. Регистрация
    reg = client.post(
        "/auth/register",
        json={
            "name": "Мария Соколова",
            "email": "maria@example.com",
            "age": 20,
            "password": "SecretPassword123",
        },
    )
    assert reg.status_code == 201
    user_data = reg.json()
    assert user_data["email"] == "maria@example.com"
    assert user_data["role"] == "user"

    # 2. Доступ к профилю без токена -> 401
    unauth = client.get("/profile/me")
    assert unauth.status_code == 401
    assert unauth.json()["error"]["code"] == "MISSING_TOKEN"

    # 3. Вход с неверным паролем -> 401
    bad_login = client.post(
        "/auth/login",
        json={"email": "maria@example.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401
    assert bad_login.json()["error"]["code"] == "INVALID_CREDENTIALS"

    # 4. Успешный вход и получение JWT
    login_resp = client.post(
        "/auth/login",
        json={"email": "maria@example.com", "password": "SecretPassword123"},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 5. Чтение и обновление профиля
    me_get = client.get("/profile/me", headers=headers)
    assert me_get.status_code == 200
    assert me_get.json()["email"] == "maria@example.com"

    me_put = client.put(
        "/profile/me",
        headers=headers,
        json={
            "name": "Мария Новая",
            "age": 21,
            "bio": "Изучаю FastAPI, Docker и Alembic",
            "city": "Калининград",
        },
    )
    assert me_put.status_code == 200
    updated = me_put.json()
    assert updated["name"] == "Мария Новая"
    assert updated["age"] == 21
    assert updated["city"] == "Калининград"
