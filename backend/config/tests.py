from django.conf import settings
from django.test import SimpleTestCase


class ProjectConfigurationTests(SimpleTestCase):
    def test_custom_user_model_is_configured(self) -> None:
        self.assertEqual(settings.AUTH_USER_MODEL, "accounts.User")

    def test_postgresql_is_the_default_database(self) -> None:
        self.assertEqual(
            settings.DATABASES["default"]["ENGINE"],
            "django.db.backends.postgresql",
        )

    def test_secret_key_is_loaded_from_environment(self) -> None:
        self.assertTrue(settings.SECRET_KEY)
        self.assertNotEqual(settings.SECRET_KEY, "django-insecure")

    def test_django_auth_and_rest_framework_are_installed(self) -> None:
        for app_name in (
            "django.contrib.auth",
            "django.contrib.contenttypes",
            "rest_framework",
            "accounts",
            "customers",
            "services",
            "common",
        ):
            self.assertIn(app_name, settings.INSTALLED_APPS)

    def test_jwt_authentication_is_the_default(self) -> None:
        self.assertEqual(
            settings.REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"],
            ["accounts.authentication.JWTAuthentication"],
        )
