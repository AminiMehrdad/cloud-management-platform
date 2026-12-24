from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from accounts.models import UserRole

User = get_user_model()

PANEL_ENV = {
    "PANEL_USERNAME": "panel-manager",
    "PANEL_PASSWORD": "example-password-123",
    "PANEL_EMAIL": "panel-manager@example.com",
    "PANEL_ROLE": "manager",
}


class EnsurePanelUserCommandTests(TestCase):
    def test_creates_panel_user_from_environment(self) -> None:
        with patch.dict("os.environ", PANEL_ENV, clear=False):
            call_command("ensure_panel_user", stdout=StringIO())

        user = User.objects.get(username="panel-manager")
        self.assertEqual(user.email, "panel-manager@example.com")
        self.assertEqual(user.role, UserRole.MANAGER)
        self.assertTrue(user.check_password("example-password-123"))

    def test_does_not_change_password_when_user_already_exists(self) -> None:
        User.objects.create_user(
            username="panel-manager",
            email="panel-manager@example.com",
            password="original-password-123",
            role=UserRole.MANAGER,
        )
        with patch.dict("os.environ", PANEL_ENV, clear=False):
            call_command("ensure_panel_user", stdout=StringIO())

        user = User.objects.get(username="panel-manager")
        self.assertTrue(user.check_password("original-password-123"))
        self.assertFalse(user.check_password("example-password-123"))

    def test_missing_password_is_rejected(self) -> None:
        env = {**PANEL_ENV, "PANEL_PASSWORD": ""}
        with patch.dict("os.environ", env, clear=False):
            with self.assertRaises(CommandError):
                call_command("ensure_panel_user", stdout=StringIO())
        self.assertFalse(User.objects.filter(username="panel-manager").exists())

    def test_invalid_role_is_rejected(self) -> None:
        env = {**PANEL_ENV, "PANEL_ROLE": "owner"}
        with patch.dict("os.environ", env, clear=False):
            with self.assertRaises(CommandError):
                call_command("ensure_panel_user", stdout=StringIO())
        self.assertFalse(User.objects.filter(username="panel-manager").exists())
