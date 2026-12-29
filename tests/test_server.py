"""GET routing and response shape through the real HTTP server."""

import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import urlopen

from app import server


class FakeDB:
    def rows(self, sql, params):
        if "dim_realty_dist" in sql:
            return [{"id": 1}]
        if "count()" in sql:
            return [{"count": 0}]
        return []


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.real_client = server.ClickHouse
        server.ClickHouse = FakeDB
        cls.http = ThreadingHTTPServer(("127.0.0.1", 0), server.RequestHandler)
        cls.thread = threading.Thread(target=cls.http.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.http.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.http.server_close()
        cls.thread.join()
        server.ClickHouse = cls.real_client

    def test_ping(self):
        with urlopen(self.base + "/ping") as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.read(), b"")

    def test_payments(self):
        with urlopen(self.base + "/realty/1/payments") as response:
            self.assertEqual(json.load(response), {"payments": [], "count": 0})

    def test_invalid_period(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(self.base + "/realty/1/readings?date_from=bad&date_to=2026-10-31")
        self.assertEqual(error.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
