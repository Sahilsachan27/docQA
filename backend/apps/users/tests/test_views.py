"""Tests for user auth views."""

import pytest
from django.contrib.auth.models import User
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def test_user():
    return User.objects.create_user(
        username="existinguser",
        email="existing@test.com",
        password="testpass123",
    )


@pytest.mark.django_db
class TestRegisterView:
    def test_register_success(self, api_client):
        response = api_client.post(
            "/api/auth/register/",
            {
                "username": "newuser",
                "email": "new@test.com",
                "password": "securepass123",
                "password_confirm": "securepass123",
            },
            format="json",
        )
        assert response.status_code == 201
        assert "tokens" in response.data
        assert "access" in response.data["tokens"]
        assert "refresh" in response.data["tokens"]
        assert response.data["user"]["username"] == "newuser"

    def test_register_password_mismatch(self, api_client):
        response = api_client.post(
            "/api/auth/register/",
            {
                "username": "newuser",
                "email": "new@test.com",
                "password": "pass123456",
                "password_confirm": "different",
            },
            format="json",
        )
        assert response.status_code == 400

    def test_register_duplicate_username(self, api_client, test_user):
        response = api_client.post(
            "/api/auth/register/",
            {
                "username": "existinguser",
                "email": "another@test.com",
                "password": "securepass123",
                "password_confirm": "securepass123",
            },
            format="json",
        )
        assert response.status_code == 400

    def test_register_duplicate_email(self, api_client, test_user):
        response = api_client.post(
            "/api/auth/register/",
            {
                "username": "newuser2",
                "email": "existing@test.com",
                "password": "securepass123",
                "password_confirm": "securepass123",
            },
            format="json",
        )
        assert response.status_code == 400

    def test_register_short_password(self, api_client):
        response = api_client.post(
            "/api/auth/register/",
            {
                "username": "newuser",
                "email": "new@test.com",
                "password": "12345",
                "password_confirm": "12345",
            },
            format="json",
        )
        assert response.status_code == 400

    def test_register_missing_fields(self, api_client):
        response = api_client.post("/api/auth/register/", {}, format="json")
        assert response.status_code == 400


@pytest.mark.django_db
class TestLoginView:
    def test_login_success(self, api_client, test_user):
        response = api_client.post(
            "/api/auth/login/",
            {"username": "existinguser", "password": "testpass123"},
            format="json",
        )
        assert response.status_code == 200
        assert "tokens" in response.data
        assert "access" in response.data["tokens"]
        assert response.data["user"]["username"] == "existinguser"

    def test_login_wrong_password(self, api_client, test_user):
        response = api_client.post(
            "/api/auth/login/",
            {"username": "existinguser", "password": "wrongpass"},
            format="json",
        )
        assert response.status_code == 401

    def test_login_nonexistent_user(self, api_client):
        response = api_client.post(
            "/api/auth/login/",
            {"username": "nouser", "password": "pass123"},
            format="json",
        )
        assert response.status_code == 401

    def test_login_missing_fields(self, api_client):
        response = api_client.post("/api/auth/login/", {}, format="json")
        assert response.status_code == 400


@pytest.mark.django_db
class TestProfileView:
    def test_profile_authenticated(self, api_client, test_user):
        api_client.force_authenticate(user=test_user)
        response = api_client.get("/api/auth/profile/")
        assert response.status_code == 200
        assert response.data["username"] == "existinguser"

    def test_profile_unauthenticated(self, api_client):
        response = api_client.get("/api/auth/profile/")
        assert response.status_code == 401


@pytest.mark.django_db
class TestJWTFlow:
    def test_full_jwt_flow(self, api_client):
        # Register
        reg_response = api_client.post(
            "/api/auth/register/",
            {
                "username": "jwtuser",
                "email": "jwt@test.com",
                "password": "securepass123",
                "password_confirm": "securepass123",
            },
            format="json",
        )
        assert reg_response.status_code == 201
        access = reg_response.data["tokens"]["access"]
        refresh = reg_response.data["tokens"]["refresh"]

        # Access protected endpoint
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        profile = api_client.get("/api/auth/profile/")
        assert profile.status_code == 200

        # Refresh token
        api_client.credentials()
        refresh_response = api_client.post(
            "/api/auth/refresh/",
            {"refresh": refresh},
            format="json",
        )
        assert refresh_response.status_code == 200
        assert "access" in refresh_response.data
