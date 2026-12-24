from rest_framework.test import APITestCase


class OpenApiDocsTests(APITestCase):
    def test_schema_lists_existing_customer_and_service_paths(self) -> None:
        response = self.client.get("/api/schema/", HTTP_ACCEPT="application/json")
        self.assertEqual(response.status_code, 200)
        paths = response.json()["paths"]
        self.assertIn("/api/v1/auth/login/", paths)
        self.assertIn("/api/v1/customers/", paths)
        self.assertIn("/api/v1/customers/{customer_id}/", paths)
        self.assertIn("/api/v1/customers/{customer_id}/services/", paths)
        self.assertIn("/api/v1/services/", paths)
        self.assertIn("/api/v1/services/{service_id}/status/", paths)
        self.assertIn("/health/live/", paths)

    def test_swagger_ui_is_available(self) -> None:
        response = self.client.get("/api/docs/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "swagger")
        self.assertContains(response, "PHP")
        self.assertContains(response, "Go Health")

    def test_php_openapi_schema_is_available(self) -> None:
        response = self.client.get("/api/docs/php.yaml")
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn("/customers/{customer_id}/", body)
        self.assertIn("/services/{service_id}/status/", body)
        self.assertIn("X-API-Key", body)

    def test_go_openapi_schema_is_available(self) -> None:
        response = self.client.get("/api/docs/go.yaml")
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn("/health/", body)
        self.assertIn("service_id", body)
