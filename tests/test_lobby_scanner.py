import http.client
from http.server import ThreadingHTTPServer
import threading
import unittest
from unittest.mock import Mock

from scripts.lobby_scanner import make_handler


class LobbyBridge(unittest.TestCase):
    origin = "https://school.example"

    def setUp(self):
        self.capture = Mock(return_value=b"test-page")
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.origin, self.capture))
        thread = threading.Thread(target=self.server.serve_forever)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, method="POST", **headers):
        client = http.client.HTTPConnection(*self.server.server_address, timeout=3)
        try:
            client.request(method, "/scan", headers={"Origin": self.origin, "X-Lobby-Scan": "1", **headers})
            response = client.getresponse()
            return response.status, response.read(), response.getheader("Access-Control-Allow-Origin")
        finally:
            client.close()

    def test_origin_and_host_checked_before_capture(self):
        for headers in ({"Origin": "https://other.example"}, {"Host": "other.example"}, {"X-Lobby-Scan": ""}):
            self.assertEqual(self.request(**headers), (403, b"", None))
        self.assertEqual(self.request("OPTIONS"), (204, b"", self.origin))
        self.capture.assert_not_called()

    def test_failure_allows_retry(self):
        self.capture.side_effect = [OSError(), b"replacement"]
        self.assertEqual(self.request(), (503, b"", self.origin))
        self.assertEqual(self.request(), (200, b"replacement", self.origin))

    def test_busy_scanner_does_not_queue_another_students_request(self):
        started, release = threading.Event(), threading.Event()
        def slow():
            started.set()
            release.wait(3)
            return b"first"
        self.capture.side_effect = slow
        with_thread = threading.Thread(target=self.request)
        with_thread.start()
        try:
            self.assertTrue(started.wait(2))
            self.assertEqual(self.request(), (409, b"", self.origin))
        finally:
            release.set()
            with_thread.join()
        self.capture.assert_called_once()
