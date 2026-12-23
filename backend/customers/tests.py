from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from accounts.models import UserRole
from customers.models import Customer
from services.models import Service, ServiceType

User = get_user_model()


class CustomerApiTests(APITestCase):
    def setUp(self) -> None:
        self.manager = User.objects.create_user(
            username="manager",
            email="manager@example.com",
            password="example-password-123",
            role=UserRole.MANAGER,
        )
        self.viewer = User.objects.create_user(
            username="viewer",
            email="viewer@example.com",
            password="example-password-123",
            role=UserRole.VIEWER,
        )

    def authenticate(self, user) -> None:
        login = self.client.post(
            "/api/v1/auth/login/",
            {"username": user.username, "password": "example-password-123"},
            format="json",
            headers={"X-Token-Delivery": "body"},
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.json()['access_token']}")

    def test_manager_can_create_and_list_customers(self) -> None:
        self.authenticate(self.manager)
        created = self.client.post(
            "/api/v1/customers/",
            {
                "first_name": "Sara",
                "last_name": "Nouri",
                "email": "Sara.Nouri@Example.com",
                "phone_number": "+989120000000",
                "registration_date": "2026-01-15",
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["email"], "sara.nouri@example.com")
        listed = self.client.get("/api/v1/customers/")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.json()["count"], 1)

    def test_duplicate_email_returns_409(self) -> None:
        self.authenticate(self.manager)
        payload = {
            "first_name": "Sara",
            "last_name": "Nouri",
            "email": "sara.nouri@example.com",
            "phone_number": "+989120000000",
            "registration_date": "2026-01-15",
        }
        self.assertEqual(self.client.post("/api/v1/customers/", payload, format="json").status_code, 201)
        conflict = self.client.post(
            "/api/v1/customers/",
            {**payload, "email": "Sara.Nouri@Example.com"},
            format="json",
        )
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(conflict.json()["error"]["code"], "conflict")

    def test_viewer_cannot_create_customer(self) -> None:
        self.authenticate(self.viewer)
        response = self.client.post(
            "/api/v1/customers/",
            {
                "first_name": "Sara",
                "last_name": "Nouri",
                "email": "sara.nouri@example.com",
                "phone_number": "+989120000000",
                "registration_date": "2026-01-15",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_delete_customer_with_services_returns_409(self) -> None:
        self.authenticate(self.manager)
        customer = Customer.objects.create(
            first_name="Sara",
            last_name="Nouri",
            email="sara.nouri@example.com",
            phone_number="+989120000000",
            registration_date="2026-01-15",
        )
        Service.objects.create(
            name="sara-vps-01",
            customer=customer,
            service_type=ServiceType.objects.get(code="vps"),
            status="active",
            creation_date="2026-02-01",
        )
        response = self.client.delete(f"/api/v1/customers/{customer.id}/")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"]["code"], "customer_has_services")

    def test_unauthenticated_list_returns_401(self) -> None:
        response = self.client.get("/api/v1/customers/")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["error"]["code"], "authentication_failed")
        self.assertEqual(response["WWW-Authenticate"], "Bearer")

    def test_invalid_page_size_and_ordering_return_400(self) -> None:
        self.authenticate(self.manager)
        page_size = self.client.get("/api/v1/customers/?page_size=51")
        self.assertEqual(page_size.status_code, 400)
        ordering = self.client.get("/api/v1/customers/?ordering=first_name")
        self.assertEqual(ordering.status_code, 400)

    def test_out_of_range_page_returns_404(self) -> None:
        self.authenticate(self.manager)
        response = self.client.get("/api/v1/customers/?page=9")
        self.assertEqual(response.status_code, 404)

    def test_patch_requires_an_updatable_field(self) -> None:
        self.authenticate(self.manager)
        customer = Customer.objects.create(
            first_name="Sara",
            last_name="Nouri",
            email="sara.nouri@example.com",
            phone_number="+989120000000",
            registration_date="2026-01-15",
        )
        response = self.client.patch(
            f"/api/v1/customers/{customer.id}/",
            {"unknown": "value"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_nested_services_require_existing_customer(self) -> None:
        self.authenticate(self.manager)
        response = self.client.get("/api/v1/customers/999/services/")
        self.assertEqual(response.status_code, 404)
