import json
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from threading import Thread
import unittest

from cashrunway.__main__ import DemoHandler


class HTTPTests(unittest.TestCase):
    def test_dashboard_and_repeatable_report(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), DemoHandler) as server:
            thread = Thread(target=server.serve_forever, kwargs={"poll_interval": .02}, daemon=True)
            thread.start()
            conn = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            try:
                conn.request("GET", "/")
                response = conn.getresponse()
                self.assertEqual(response.status, 200)
                self.assertIn(b"CashRunway", response.read())
                headers = {"Content-Type": "application/json"}
                conn.request("POST", "/api/simulate", json.dumps({"extra_delay": 0, "trials": 50}), headers)
                response = conn.getresponse()
                self.assertEqual(response.status, 200)
                report = json.loads(response.read())
                self.assertEqual(report["typical"], report["stress"])
                conn.request("POST", "/api/simulate", b'{"trials":false}', headers)
                response = conn.getresponse()
                self.assertEqual(response.status, 400)
                response.read()
            finally:
                conn.close()
                server.shutdown()
                thread.join(timeout=3)
