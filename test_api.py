import json
import threading
import unittest
from http.client import HTTPConnection
from app import Handler, HOST, HTTPServer, JobService


class ApiTests(unittest.TestCase):
    def test_application_lifecycle(self):
        with HTTPServer((HOST, 0), Handler) as server:
            def run():
                server.jobs = JobService(":memory:")
                try:
                    server.serve_forever(poll_interval=0.02)
                finally:
                    server.jobs.db.close()

            thread = threading.Thread(target=run)
            thread.start()
            try:
                def request(method, path, body=None, status=200):
                    client = HTTPConnection(HOST, server.server_port, timeout=3)
                    try:
                        client.request(method, path, json.dumps(body) if body else None,
                                       {"Origin": f"http://{HOST}:{server.server_port}"})
                        response = client.getresponse()
                        self.assertEqual(response.status, status)
                        data = response.read()
                        return json.loads(data) if path.startswith("/jobs") else data
                    finally:
                        client.close()

                for path in ["/", "/style.css", "/app.js"]:
                    self.assertTrue(request("GET", path))
                request("POST", "/jobs", {"company": "X"}, 400)
                job = dict(company="X", role="Engineer", applied="2025-01-01", stage="Interview")
                result = request("POST", "/jobs", job)
                path = "/jobs/" + str(result["jobs"][0]["id"])
                request("PUT", path, dict(job, stage="Rejected", interviewed=True))
                self.assertEqual(request("GET", "/jobs")["rate"], 100)
                self.assertEqual(request("DELETE", path)["total"], 0)
            finally:
                server.shutdown()
                thread.join()
