import base64
import unittest
from unittest.mock import patch

from aiohttp import CookieJar
from aiohttp.test_utils import TestClient, TestServer

from approval import identity
from approval.db import database, now
from approval.web import app
from tests.support import Fixture


class HttpWorkflow(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.f = Fixture()
        self.addCleanup(self.f.close)
        self.origin = "http://127.0.0.1:8080"
        self.client = TestClient(
            TestServer(app(self.origin, worker=False)),
            cookie_jar=CookieJar(unsafe=True),
        )
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)

    async def post(self, url, data):
        return await self.client.post(url, json=data, headers={"Origin": self.origin})

    async def login(self, person):
        role = self.f.users[person]["role"]
        res = await self.post(
            "/api/login",
            {
                "role": role,
                "login": person,
                "password": self.f.pin if role == "student" else self.f.secret,
            },
        )
        self.assertEqual(res.status, 200)

    async def test_http_roundtrip_and_public_private_boundary(self):
        self.assertEqual((await self.client.get("/api/admin")).status, 401)
        await self.login("2601")
        payload = {
            "nonce": "http1",
            "filename": "사용신청.pdf",
            "file": base64.b64encode(self.f.pdf()).decode(),
        }
        d = await self.post("/api/docs", payload)
        self.assertEqual(d.status, 201, await d.text())
        receipt = await d.json()
        path = "/api/docs/" + str(receipt["id"])
        await self.login("teacher")
        detail = await (await self.client.get(path)).json()
        self.assertEqual(
            (
                await self.client.get(path + "/page.png?v=" + str(detail["stamp"]))
            ).content_type,
            "image/png",
        )
        res = await self.post(
            path + "/decision",
            {"action": "revise", "reason": "개인 수정 내용", "stamp": detail["stamp"]},
        )
        self.assertEqual(res.status, 200)
        await self.login("2602")
        for endpoint in (path, path + "/page.png?v=3", path + "/print.pdf"):
            self.assertEqual((await self.client.get(endpoint)).status, 404)
        self.assertEqual((await self.client.get("/api/admin")).status, 403)
        await self.login("2601")
        detail = await (await self.client.get(path)).json()
        self.assertEqual(detail["events"][0]["reason"], "개인 수정 내용")
        r = await self.post(
            path + "/revision",
            {
                "stamp": detail["stamp"],
                "marks": [
                    {"kind": "strike", "page": 0, "x": 0.1, "y": 0.2, "end": 0.4}
                ],
            },
        )
        self.assertEqual(r.status, 200, await r.text())
        public = await (await self.client.get("/api/board")).json()
        self.assertEqual(
            public["items"], [{"code": receipt["code"], "status": "pending"}]
        )
        await self.post("/api/logout", {})
        self.assertEqual((await self.client.get(path)).status, 401)

    async def test_polling_does_not_extend_kiosk_session(self):
        await self.login("2601")
        with database(True) as con:
            con.execute("UPDATE sessions SET touched=?", (now() - 119,))
        self.assertEqual((await self.client.get("/api/docs")).status, 200)
        with patch.object(identity, "now", return_value=now() + 2):
            self.assertEqual((await self.client.get("/api/docs")).status, 401)

    async def test_csrf_login_throttle_and_bad_file(self):
        r = await self.client.post(
            "/api/login", json={}, headers={"Origin": "https://example.invalid"}
        )
        self.assertEqual(r.status, 403)
        await self.login("2601")
        r = await self.post(
            "/api/docs", {"nonce": "bad", "filename": "scan.pdf", "file": "QQ=="}
        )
        self.assertEqual(r.status, 400)
        self.assertEqual(r.headers["Cache-Control"], "no-store")
        for _ in range(10):
            r = await self.post(
                "/api/login",
                {"role": "student", "login": "9999", "password": self.f.pin},
            )
            self.assertEqual(r.status, 401)
        r = await self.post(
            "/api/login", {"role": "student", "login": "9999", "password": self.f.pin}
        )
        self.assertEqual(r.status, 429)
