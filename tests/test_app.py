import io
import unittest

from app import app, clean_value, read_csv_stream


class CleaningWorkbenchTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_string_operations(self):
        self.assertEqual(clean_value("  HELLO  ", {"operation": "strip"}), "HELLO")
        self.assertEqual(clean_value("HELLO", {"operation": "lower"}), "hello")
        self.assertEqual(clean_value("hello world", {"operation": "title"}), "Hello World")
        self.assertEqual(clean_value("a   b", {"operation": "collapse_spaces"}), "a b")

    def test_csv_reader_trims_headers(self):
        columns, rows = read_csv_stream(io.BytesIO(b" name ,city\nAlice,Delhi\n"))
        self.assertEqual(columns, ["name", "city"])
        self.assertEqual(rows[0]["name"], "Alice")

    def test_sample_endpoint(self):
        response = self.client.get("/api/sample")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["count"], 12)
        self.assertIn("customer_name", payload["columns"])

    def test_health_endpoint(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "ok")


if __name__ == "__main__":
    unittest.main()
