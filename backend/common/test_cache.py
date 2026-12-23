from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import transaction
from rest_framework.test import APITestCase

from accounts.models import UserRole
from common.cache import customer_detail_key, service_detail_key, service_types_key
from customers.models import Customer
from services.models import OutboxEvent, Service, ServiceType
from services.operations import change_service_status

User = get_user_model()


class CacheApiTests(APITestCase):
    def setUp(self) -> None:
        cache.clear()
        self.manager = User.objects.create_user(
            username="manager",
            email="manager@example.com",
            password="example-password-123",
            role=UserRole.MANAGER,
        )
        self.customer = Customer.objects.create(
            first_name="Sara",
            last_name="Nouri",
            email="sara.nouri@example.com",
            phone_number="+989120000000",
            registration_date="2026-01-15",
        )
        login = self.client.post(
            "/api/v1/auth/login/",
            {"username": "manager", "password": "example-password-123"},
            format="json",
            headers={"X-Token-Delivery": "body"},
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.json()['access_token']}")

    def test_customer_detail_is_cached_and_invalidated_on_update(self) -> None:
        first = self.client.get(f"/api/v1/customers/{self.customer.id}/")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(cache.get(customer_detail_key(self.customer.id))["first_name"], "Sara")

        Customer.objects.filter(pk=self.customer.id).update(first_name="Changed")
        cached = self.client.get(f"/api/v1/customers/{self.customer.id}/")
        self.assertEqual(cached.json()["first_name"], "Sara")

        with self.captureOnCommitCallbacks(execute=True):
            updated = self.client.patch(
                f"/api/v1/customers/{self.customer.id}/",
                {"first_name": "Mina"},
                format="json",
            )
        self.assertEqual(updated.status_code, 200)
        fresh = self.client.get(f"/api/v1/customers/{self.customer.id}/")
        self.assertEqual(fresh.json()["first_name"], "Mina")

    def test_service_detail_is_invalidated_after_status_change(self) -> None:
        service = Service.objects.create(
            name="sara-vps-01",
            customer=self.customer,
            service_type=ServiceType.objects.get(code="vps"),
            status="active",
            creation_date="2026-02-01",
        )
        first = self.client.get(f"/api/v1/services/{service.id}/")
        self.assertEqual(first.json()["status"], "active")
        self.assertEqual(cache.get(service_detail_key(service.id))["status"], "active")

        with self.captureOnCommitCallbacks(execute=True):
            changed = self.client.post(
                f"/api/v1/services/{service.id}/status/",
                {"status": "suspended"},
                format="json",
            )
        self.assertEqual(changed.status_code, 200)
        fresh = self.client.get(f"/api/v1/services/{service.id}/")
        self.assertEqual(fresh.json()["status"], "suspended")

    def test_customer_update_invalidates_nested_service_cache(self) -> None:
        service = Service.objects.create(
            name="sara-vps-01",
            customer=self.customer,
            service_type=ServiceType.objects.get(code="vps"),
            status="active",
            creation_date="2026-02-01",
        )
        self.client.get(f"/api/v1/services/{service.id}/")
        with self.captureOnCommitCallbacks(execute=True):
            self.client.patch(
                f"/api/v1/customers/{self.customer.id}/",
                {"first_name": "Mina"},
                format="json",
            )
        fresh = self.client.get(f"/api/v1/services/{service.id}/")
        self.assertEqual(fresh.json()["customer"]["first_name"], "Mina")

    def test_service_type_catalog_is_cached(self) -> None:
        response = self.client.get("/api/v1/service-types/")
        self.assertEqual(response.status_code, 200)
        cached = cache.get(service_types_key(True))
        self.assertIsNotNone(cached)
        self.assertEqual(len(cached), response.json()["count"])

    def test_cache_failure_falls_back_to_database(self) -> None:
        with patch("common.cache.cache.get", side_effect=RuntimeError("redis unavailable")):
            response = self.client.get(f"/api/v1/customers/{self.customer.id}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["email"], "sara.nouri@example.com")

    def test_rolled_back_status_change_keeps_cache_and_skips_outbox(self) -> None:
        service = Service.objects.create(
            name="sara-vps-01",
            customer=self.customer,
            service_type=ServiceType.objects.get(code="vps"),
            status="active",
            creation_date="2026-02-01",
        )
        self.client.get(f"/api/v1/services/{service.id}/")
        self.assertEqual(cache.get(service_detail_key(service.id))["status"], "active")

        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                change_service_status(
                    user=self.manager,
                    service_id=service.id,
                    new_status="suspended",
                    reason="rollback-test",
                )
                raise RuntimeError("force rollback")

        service.refresh_from_db()
        self.assertEqual(service.status, "active")
        self.assertEqual(service.event_version, 0)
        self.assertEqual(OutboxEvent.objects.count(), 0)
        cached = self.client.get(f"/api/v1/services/{service.id}/")
        self.assertEqual(cached.json()["status"], "active")
