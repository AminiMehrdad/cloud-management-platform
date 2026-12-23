from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from accounts.models import UserRole
from customers.models import Customer
from services.models import OutboxEvent, Service, ServiceStatusHistory, ServiceType
from services.publisher import publish_pending_batch

User = get_user_model()


class ServiceApiTests(APITestCase):
    def setUp(self) -> None:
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

    def test_create_service_writes_history_without_outbox(self) -> None:
        response = self.client.post(
            "/api/v1/services/",
            {
                "name": "sara-vps-01",
                "customer_id": self.customer.id,
                "service_type_id": ServiceType.objects.get(code="vps").id,
                "creation_date": "2026-02-01",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        service_id = response.json()["id"]
        self.assertEqual(ServiceStatusHistory.objects.filter(service_id=service_id).count(), 1)
        self.assertEqual(OutboxEvent.objects.count(), 0)

    def test_status_change_writes_history_and_outbox(self) -> None:
        service = Service.objects.create(
            name="sara-vps-01",
            customer=self.customer,
            service_type=ServiceType.objects.get(code="vps"),
            status="active",
            creation_date="2026-02-01",
        )
        response = self.client.post(
            f"/api/v1/services/{service.id}/status/",
            {"status": "suspended", "reason": "Non-payment"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "suspended")
        self.assertEqual(ServiceStatusHistory.objects.filter(service=service).count(), 1)
        event = OutboxEvent.objects.get()
        self.assertEqual(event.status, "pending")
        self.assertEqual(event.payload["event_id"], str(event.event_id))
        self.assertEqual(event.payload["version"], 1)
        self.assertEqual(event.payload["service_id"], service.id)
        service.refresh_from_db()
        self.assertEqual(service.event_version, 1)

        second = self.client.post(
            f"/api/v1/services/{service.id}/status/",
            {"status": "active"},
            format="json",
        )
        self.assertEqual(second.status_code, 200)
        versions = list(OutboxEvent.objects.order_by("id").values_list("payload__version", flat=True))
        self.assertEqual(versions, [1, 2])

    def test_noop_status_update_writes_nothing(self) -> None:
        service = Service.objects.create(
            name="sara-vps-01",
            customer=self.customer,
            service_type=ServiceType.objects.get(code="vps"),
            status="active",
            creation_date="2026-02-01",
        )
        response = self.client.post(
            f"/api/v1/services/{service.id}/status/",
            {"status": "active"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ServiceStatusHistory.objects.count(), 0)
        self.assertEqual(OutboxEvent.objects.count(), 0)

    def test_inactive_service_type_returns_400(self) -> None:
        service_type = ServiceType.objects.get(code="vps")
        service_type.is_active = False
        service_type.save(update_fields=["is_active"])
        response = self.client.post(
            "/api/v1/services/",
            {
                "name": "sara-vps-01",
                "customer_id": self.customer.id,
                "service_type_id": service_type.id,
                "creation_date": "2026-02-01",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_service_types_and_lists_are_available(self) -> None:
        types = self.client.get("/api/v1/service-types/")
        self.assertEqual(types.status_code, 200)
        self.assertGreaterEqual(types.json()["count"], 2)
        created = self.client.post(
            "/api/v1/services/",
            {
                "name": "sara-vps-01",
                "customer_id": self.customer.id,
                "service_type_id": ServiceType.objects.get(code="vps").id,
                "creation_date": "2026-02-01",
            },
            format="json",
        )
        service_id = created.json()["id"]
        listed = self.client.get("/api/v1/services/")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.json()["results"][0]["customer"]["id"], self.customer.id)
        nested = self.client.get(f"/api/v1/customers/{self.customer.id}/services/")
        self.assertEqual(nested.status_code, 200)
        history = self.client.get(f"/api/v1/services/{service_id}/status-history/")
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.json()["results"][0]["old_status"], None)

    def test_missing_service_type_returns_404(self) -> None:
        response = self.client.post(
            "/api/v1/services/",
            {
                "name": "sara-vps-01",
                "customer_id": self.customer.id,
                "service_type_id": 999,
                "creation_date": "2026-02-01",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 404)

    def test_publisher_marks_published_only_after_confirm(self) -> None:
        event = OutboxEvent.objects.create(
            event_type="service.status_changed",
            payload={"event_id": "11111111-1111-1111-1111-111111111111", "service_id": 1, "version": 1},
        )
        channel = MagicMock()
        connection = MagicMock()
        connection.channel.return_value = channel
        with patch("services.publisher._connect", return_value=connection):
            published = publish_pending_batch()
        self.assertEqual(published, 1)
        channel.confirm_delivery.assert_called_once()
        channel.basic_publish.assert_called_once()
        publish_kwargs = channel.basic_publish.call_args.kwargs
        self.assertTrue(publish_kwargs["mandatory"])
        self.assertEqual(publish_kwargs["properties"].delivery_mode, 2)
        event.refresh_from_db()
        self.assertEqual(event.status, OutboxEvent.Status.PUBLISHED)
        self.assertIsNotNone(event.published_at)

    def test_publisher_declares_and_binds_topology_before_publish(self) -> None:
        OutboxEvent.objects.create(
            event_type="service.status_changed",
            payload={"event_id": "11111111-1111-1111-1111-111111111111", "service_id": 1, "version": 1},
        )
        channel = MagicMock()
        connection = MagicMock()
        connection.channel.return_value = channel
        with patch("services.publisher._connect", return_value=connection):
            publish_pending_batch()
        declared = [call.kwargs.get("queue") or call.args[0] for call in channel.queue_declare.call_args_list]
        self.assertIn("service.status_changed", declared)
        self.assertIn("service.status_changed.dlq", declared)
        channel.queue_bind.assert_called()
        self.assertLess(
            channel.method_calls.index(next(call for call in channel.method_calls if call[0] == "queue_bind")),
            channel.method_calls.index(next(call for call in channel.method_calls if call[0] == "basic_publish")),
        )

    def test_publisher_leaves_pending_when_publish_fails(self) -> None:
        event = OutboxEvent.objects.create(
            event_type="service.status_changed",
            payload={"event_id": "11111111-1111-1111-1111-111111111111", "service_id": 1, "version": 1},
        )
        channel = MagicMock()
        channel.basic_publish.side_effect = RuntimeError("broker unavailable")
        connection = MagicMock()
        connection.channel.return_value = channel
        with patch("services.publisher._connect", return_value=connection):
            with self.assertRaises(RuntimeError):
                publish_pending_batch()
        event.refresh_from_db()
        self.assertEqual(event.status, OutboxEvent.Status.PENDING)
        self.assertIsNone(event.published_at)
