from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from accounts.models import UserRole

User = get_user_model()


class CustomUserModelTests(TestCase):
    def test_auth_user_model_is_accounts_user(self) -> None:
        self.assertEqual(User._meta.label, "accounts.User")
        self.assertEqual(User._meta.db_table, "users")

    def test_role_field_accepts_application_roles(self) -> None:
        for role in (UserRole.ADMIN, UserRole.MANAGER, UserRole.VIEWER):
            user = User.objects.create_user(
                username=f"{role}-user",
                email=f"{role}@example.com",
                password="example-password-123",
                role=role,
            )
            self.assertEqual(user.role, role)

    def test_default_role_is_viewer(self) -> None:
        user = User.objects.create_user(
            username="viewer-default",
            email="viewer-default@example.com",
            password="example-password-123",
        )
        self.assertEqual(user.role, UserRole.VIEWER)

    def test_admin_role_does_not_grant_django_staff_or_superuser(self) -> None:
        user = User.objects.create_user(
            username="app-admin",
            email="app-admin@example.com",
            password="example-password-123",
            role=UserRole.ADMIN,
        )
        self.assertEqual(user.role, UserRole.ADMIN)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_invalid_role_is_rejected(self) -> None:
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                User.objects.create_user(
                    username="bad-role",
                    email="bad-role@example.com",
                    password="example-password-123",
                    role="owner",
                )


class AuthApiTests(TestCase):
    def setUp(self) -> None:
        self.user = User.objects.create_user(
            username="manager.one",
            email="manager.one@example.com",
            password="example-password-123",
            role=UserRole.MANAGER,
            first_name="Mina",
            last_name="Rahimi",
        )

    def test_login_requires_token_delivery_header(self) -> None:
        response = self.client.post(
            "/api/v1/auth/login/",
            {"username": "manager.one", "password": "example-password-123"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "validation_error")

    def test_cookie_login_sets_refresh_cookie_and_hides_refresh_token(self) -> None:
        response = self.client.post(
            "/api/v1/auth/login/",
            {"username": "manager.one", "password": "example-password-123"},
            content_type="application/json",
            headers={"X-Token-Delivery": "cookie"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("refresh_token", response.json())
        self.assertIn("refresh_token", response.cookies)
        self.assertEqual(response.json()["user"]["role"], "manager")
        self.assertNotIn("is_staff", response.json()["user"])

    def test_body_login_returns_refresh_token(self) -> None:
        response = self.client.post(
            "/api/v1/auth/login/",
            {"username": "manager.one", "password": "example-password-123"},
            content_type="application/json",
            headers={"X-Token-Delivery": "body"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("refresh_token", response.json())

    def test_refresh_reuse_revokes_family(self) -> None:
        login = self.client.post(
            "/api/v1/auth/login/",
            {"username": "manager.one", "password": "example-password-123"},
            content_type="application/json",
            headers={"X-Token-Delivery": "body"},
        )
        first_refresh = login.json()["refresh_token"]
        rotated = self.client.post(
            "/api/v1/auth/refresh/",
            {"refresh_token": first_refresh},
            content_type="application/json",
            headers={"X-Token-Delivery": "body"},
        )
        self.assertEqual(rotated.status_code, 200)
        reuse = self.client.post(
            "/api/v1/auth/refresh/",
            {"refresh_token": first_refresh},
            content_type="application/json",
            headers={"X-Token-Delivery": "body"},
        )
        self.assertEqual(reuse.status_code, 401)
        second = self.client.post(
            "/api/v1/auth/refresh/",
            {"refresh_token": rotated.json()["refresh_token"]},
            content_type="application/json",
            headers={"X-Token-Delivery": "body"},
        )
        self.assertEqual(second.status_code, 401)

    def test_logout_after_rotation_returns_204(self) -> None:
        login = self.client.post(
            "/api/v1/auth/login/",
            {"username": "manager.one", "password": "example-password-123"},
            content_type="application/json",
            headers={"X-Token-Delivery": "body"},
        )
        first_refresh = login.json()["refresh_token"]
        access = login.json()["access_token"]
        rotated = self.client.post(
            "/api/v1/auth/refresh/",
            {"refresh_token": first_refresh},
            content_type="application/json",
            headers={"X-Token-Delivery": "body"},
        )
        logout = self.client.post(
            "/api/v1/auth/logout/",
            {"refresh_token": first_refresh},
            content_type="application/json",
            headers={
                "X-Token-Delivery": "body",
                "Authorization": f"Bearer {access}",
            },
        )
        self.assertEqual(logout.status_code, 204)
        failed = self.client.post(
            "/api/v1/auth/refresh/",
            {"refresh_token": rotated.json()["refresh_token"]},
            content_type="application/json",
            headers={"X-Token-Delivery": "body"},
        )
        self.assertEqual(failed.status_code, 401)

    def test_refresh_ignores_invalid_access_token(self) -> None:
        login = self.client.post(
            "/api/v1/auth/login/",
            {"username": "manager.one", "password": "example-password-123"},
            content_type="application/json",
            headers={"X-Token-Delivery": "body"},
        )
        response = self.client.post(
            "/api/v1/auth/refresh/",
            {"refresh_token": login.json()["refresh_token"]},
            content_type="application/json",
            headers={
                "X-Token-Delivery": "body",
                "Authorization": "Bearer invalid-access-token",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["expires_in"], 900)

    def test_me_returns_current_user_without_sensitive_fields(self) -> None:
        login = self.client.post(
            "/api/v1/auth/login/",
            {"username": "manager.one", "password": "example-password-123"},
            content_type="application/json",
            headers={"X-Token-Delivery": "body"},
        )
        response = self.client.get(
            "/api/v1/auth/me/",
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["username"], "manager.one")
        self.assertNotIn("password", response.json())
        self.assertNotIn("is_staff", response.json())
        self.assertNotIn("is_superuser", response.json())

    def test_cookie_refresh_requires_csrf(self) -> None:
        csrf_client = self.client_class(enforce_csrf_checks=True)
        login = csrf_client.post(
            "/api/v1/auth/login/",
            {"username": "manager.one", "password": "example-password-123"},
            content_type="application/json",
            headers={"X-Token-Delivery": "cookie"},
        )
        self.assertEqual(login.status_code, 200)
        csrf_token = csrf_client.cookies["csrftoken"].value
        missing = csrf_client.post(
            "/api/v1/auth/refresh/",
            {},
            content_type="application/json",
            headers={"X-Token-Delivery": "cookie"},
        )
        self.assertEqual(missing.status_code, 403)
        self.assertEqual(missing.json()["error"]["code"], "csrf_failed")
        refreshed = csrf_client.post(
            "/api/v1/auth/refresh/",
            {},
            content_type="application/json",
            headers={
                "X-Token-Delivery": "cookie",
                "X-CSRFToken": csrf_token,
            },
        )
        self.assertEqual(refreshed.status_code, 200)
        self.assertNotIn("refresh_token", refreshed.json())
