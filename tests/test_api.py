import unittest
from fastapi.testclient import TestClient
from app.main import create_app
from app.metrics import Metrics


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app())

    def test_health(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})

    def test_success_and_simulated_failure(self):
        success = self.client.get("/api/orders")
        self.assertEqual(success.status_code, 200)
        self.assertIn("x-request-id", success.headers)
        self.assertEqual(self.client.get("/api/orders?scenario=error").status_code, 503)
        output = self.client.get("/metrics").text
        self.assertIn('lab_http_requests_total{route="/api/orders",status="200"} 1', output)
        self.assertIn('lab_http_requests_total{route="/api/orders",status="503"} 1', output)

    def test_invalid_scenario(self):
        self.assertEqual(self.client.get("/api/catalog?scenario=bogus").status_code, 422)

    def test_unknown_routes_do_not_create_labels(self):
        self.client.get("/unknown")
        self.assertNotIn("unknown", self.client.get("/metrics").text)

    def test_histogram_is_cumulative(self):
        metrics = Metrics()
        metrics.observe("/api/orders", 200, 0.08)
        metrics.observe("/api/orders", 200, 0.6)
        out = metrics.render()
        for bucket, expected in [("0.05", 0), ("0.1", 1), ("1", 2), ("+Inf", 2)]:
            self.assertIn(f'lab_http_request_duration_seconds_bucket{{route="/api/orders",status="200",le="{bucket}"}} {expected}', out)


if __name__ == "__main__":
    unittest.main()
