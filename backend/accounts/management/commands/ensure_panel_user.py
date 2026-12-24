from __future__ import annotations

import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from accounts.models import UserRole

User = get_user_model()


class Command(BaseCommand):
    help = "Create the panel user from environment variables if it does not exist."

    def handle(self, *args, **options):
        username = os.environ.get("PANEL_USERNAME", "").strip()
        password = os.environ.get("PANEL_PASSWORD", "")
        email = os.environ.get("PANEL_EMAIL", "").strip()
        role = os.environ.get("PANEL_ROLE", UserRole.MANAGER).strip() or UserRole.MANAGER

        if not username or not password:
            raise CommandError("PANEL_USERNAME and PANEL_PASSWORD must be set.")
        if not email:
            raise CommandError("PANEL_EMAIL must be set.")
        if role not in UserRole.values:
            raise CommandError("PANEL_ROLE must be admin, manager, or viewer.")

        existing = User.objects.filter(username=username).first()
        if existing is not None:
            self.stdout.write(f"Panel user '{username}' already exists.")
            return

        if User.objects.filter(email__iexact=email).exists():
            raise CommandError("PANEL_EMAIL is already used by another user.")

        User.objects.create_user(
            username=username,
            email=email,
            password=password,
            role=role,
        )
        self.stdout.write(f"Created panel user '{username}'.")
