from django.test import SimpleTestCase
from django.urls import reverse


class LiveHealthEndpointTests(SimpleTestCase):
    def test_health_live_returns_simple_json(self) -> None:
        response = self.client.get("/health/live/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(response.json(), {"status": "ok"})

    def test_health_live_does_not_expose_sensitive_details(self) -> None:
        payload = self.client.get("/health/live/").json()
        serialized = str(payload).lower()

        self.assertEqual(set(payload.keys()), {"status"})
        for fragment in (
            "secret",
            "password",
            "token",
            "database",
            "postgres",
            "traceback",
        ):
            self.assertNotIn(fragment, serialized)

    def test_health_live_named_route(self) -> None:
        self.assertEqual(reverse("health-live"), "/health/live/")
