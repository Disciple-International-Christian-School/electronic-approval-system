import asyncio
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pymupdf
from aiohttp import CookieJar
from aiohttp.test_utils import TestClient, TestServer

from approval.app import make_app
from approval.auth import Sessions
from approval.demo import ACCOUNTS, seed, verify
from approval.documents import annotate, ingest, page_image
from approval.notices import tick
from approval.store import Problem, Store


def specimen(text="Form: Computer Lab", pages=1):
    with pymupdf.open() as doc:
        for _ in range(pages):
            doc.new_page().insert_text((50, 80), text, fontsize=18)
        return doc.tobytes()


class Workflow(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.now = 100
        self.store = Store(Path(folder.name) / "test.sqlite", lambda: self.now)
        seed(self.store)
        self.admin, self.a, self.b, self.student = [
            self.store.person(p[0]) for p in ACCOUNTS
        ]
        self.number = "9901"
        self.route = "컴퓨터실 사용"
        self.pdf = specimen()
        self.id = self.store.intake(self.admin, self.pdf, "")
        self.store.match(self.admin, self.id, self.number, self.route)

    def decide(self, actor, action, step=0, version=1, reason=""):
        self.store.decide(actor, self.id, version, step, action, reason)

    def view(self, who=None):
        return self.store.detail(who or self.admin, self.id)

    def test_sequential_and_archive(self):
        self.assertEqual(
            self.store.listing(), [{"receipt": self.id, "state": "waiting"}]
        )
        with self.assertRaises(Problem):
            self.decide(self.b, "approve")
        self.store.route(self.admin, self.route, [self.b["id"]])
        self.decide(self.a, "approve")
        self.assertEqual(self.view()["reviewer"], self.b["name"])
        self.decide(self.b, "approve", step=1)
        self.assertEqual(self.view()["state"], "approved")
        self.assertEqual(self.store.detail(self.a, self.id, True), (self.pdf, 1))
        with self.assertRaises(Problem):
            self.store.revise(self.student, self.id, 1, 1, b"new")

    def test_retried_upload_and_append_only_log(self):
        first = self.store.intake(self.admin, self.pdf, "", "attempt", "original")
        self.assertEqual(
            first, self.store.intake(self.admin, self.pdf, "", "attempt", "original")
        )
        with self.assertRaises(Problem):
            self.store.intake(self.admin, self.pdf, "", "attempt", "different")
        with self.assertRaises(sqlite3.IntegrityError), self.store.db(True) as db:
            db.execute("DELETE FROM history WHERE receipt=?", (first,))

    def test_concurrent_decisions(self):
        def click(_):
            try:
                self.decide(self.a, "approve")
                return 200
            except Problem as error:
                return error.status

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(click, range(2))), [200, 409])
        self.assertEqual(
            sum(e["action"] == "approve" for e in self.view()["history"]), 1
        )
        self.assertEqual(self.view()["step"], 1)

    def test_student_version_and_returned_case(self):
        self.decide(self.a, "approve")
        self.decide(self.b, "changes", step=1, reason="시간을 고쳐 주세요")
        self.assertEqual(
            self.view(self.student)["history"][-1]["reason"], "시간을 고쳐 주세요"
        )
        with self.assertRaises(Problem):
            self.decide(self.b, "approve", step=1)
        updated = annotate(
            self.pdf,
            [
                {"kind": "text", "text": "수정", "page": 0, "x": 0.3, "y": 0.4},
                {"kind": "strike", "page": 0, "x": 0.1, "y": 0.2, "end": 0.2},
            ],
        )
        self.store.revise(self.student, self.id, 1, 1, updated)
        self.assertEqual(self.view()["version"], 2)
        self.assertEqual(self.view()["reviewer"], self.a["name"])
        with self.assertRaises(Problem):
            self.decide(self.a, "approve", version=1)
        self.decide(self.a, "reject", version=2, reason="다시 신청")
        self.store.revise(self.student, self.id, 2, 0, specimen("New request"))
        self.assertEqual(self.view()["version"], 3)
        self.assertEqual(len({e["digest"] for e in self.view()["history"]}), 3)
        with self.store.db() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM cases").fetchone()[0], 1)
            self.assertNotEqual(
                db.execute("SELECT pdf FROM cases").fetchone()[0], self.pdf
            )

    def test_direct_reviewer_edit_is_never_an_approval(self):
        self.decide(self.a, "approve")
        self.store.revise(self.b, self.id, 1, 1, specimen("corrected"))
        self.assertEqual(self.view()["reviewer"], self.a["name"])
        self.assertFalse(
            any(
                h["action"] == "approve" and h["version"] == 2
                for h in self.view()["history"]
            )
        )

    def test_reasons_access_and_roster(self):
        for action in ("reject", "changes"):
            with self.assertRaises(Problem):
                self.decide(self.a, action, reason=" ")
        self.store.add_person(self.admin, "other", "student", "테스트", "9902", None)
        other = self.store.person("other")
        self.assertEqual(self.store.listing(other), [])
        for person in (other, self.b):
            with self.assertRaises(Problem):
                self.store.detail(person, self.id, True)
        with self.assertRaises(Problem):
            self.store.route(self.student, self.route, [self.a["id"]])
        with self.assertRaises(Problem):
            self.store.route(self.admin, self.route, [self.student["id"]])
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.add_person(
                self.admin, "copy", "student", "다른 학생", "9901", None
            )

    def test_recognition_holds_ambiguous_identity_and_type(self):
        exact = "학번: 9901\n성명: 가상 학생\n문서명: 컴퓨터실 사용"
        for text in (
            exact.replace("9901", "9902"),
            exact.replace("가상 학생", "이름 오류"),
            exact + "\n학번: 9902",
            exact + "\n문서명: 기타",
            "",
        ):
            receipt = self.store.intake(self.admin, self.pdf, text)
            self.assertEqual(
                self.store.detail(self.admin, receipt)["state"], "submitted"
            )
            with self.assertRaises(Problem):
                self.store.detail(self.student, receipt)
        receipt = self.store.intake(self.admin, self.pdf, exact)
        self.assertEqual(self.store.detail(self.student, receipt)["state"], "waiting")

    def test_reminder_boundary_stale_suppression_and_retry(self):
        deliveries = []

        def send(*args):
            deliveries.append(args)

        tick(self.store, send)
        self.now += 7199
        tick(self.store, send)
        self.assertEqual(len(deliveries), 1)
        self.now += 1
        tick(self.store, send)
        tick(self.store, send)
        self.assertEqual([d[2] for d in deliveries], ["assigned", "reminder"])
        self.decide(self.a, "approve")

        def fail(*args):
            raise OSError("offline")

        tick(self.store, fail)
        self.now += 61
        tick(self.store, send)
        self.assertEqual(deliveries[-1], (self.b["email"], self.id, "assigned"))
        self.now += 7200
        tick(self.store)  # queued but not yet sent
        self.decide(self.b, "changes", step=1, reason="편집")
        tick(self.store, send)
        self.assertEqual(len(deliveries), 3)

    def test_file_validation_and_page_preservation(self):
        clean, _ = ingest(specimen(pages=2), "")
        self.assertEqual(page_image(clean, 1)[1], 2)
        for bad in (b"<html>bad</html>", specimen(pages=9)):
            with self.assertRaises(Problem):
                ingest(bad, "")
        with self.assertRaises(Problem):
            annotate(
                clean, [{"kind": "text", "page": 2, "x": 0.2, "y": 0.1, "text": "no"}]
            )

    def test_sessions_inactivity_and_attempt_limits(self):
        t = [0]
        auth = Sessions(self.store, verify, lambda: t[0])

        async def run():
            token, _ = await auth.login("student", "9901", "123456", "desk")
            t[0] = 89
            self.assertEqual(auth.actor(token)["role"], "student")
            t[0] = 90
            with self.assertRaises(Problem):
                auth.actor(token)
            for _ in range(6):
                with self.assertRaises(Problem):
                    await auth.login("student", "9901", "000000", "desk")
            with self.assertRaises(Problem) as err:
                await auth.login("student", "9901", "123456", "desk")
            self.assertEqual(err.exception.status, 429)

        asyncio.run(run())


class AccessAPI(unittest.IsolatedAsyncioTestCase):
    async def test_private_http_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "test.sqlite")
            seed(store)
            admin = store.person(ACCOUNTS[0][0])
            receipt = store.intake(admin, specimen(), "")
            app = make_app(store, verify, demo=True)
            async with TestClient(
                TestServer(app), cookie_jar=CookieJar(unsafe=True)
            ) as client:
                path = "/api/cases/" + receipt
                headers = {"X-DICS-Request": "1"}
                res = await client.get(path + "/document?v=1")
                self.assertEqual(res.status, 401)
                self.assertIn("no-store", res.headers["Cache-Control"])
                self.assertEqual((await client.post("/api/logout")).status, 403)
                res = await client.post(
                    "/api/login",
                    json={"mode": "student", "login": "9901", "password": "123456"},
                    headers=headers,
                )
                self.assertEqual(res.status, 200)
                self.assertEqual((await client.get("/api/config")).status, 403)
                self.assertEqual((await client.get(path)).status, 403)
                store.match(admin, receipt, "9901", "컴퓨터실 사용")
                self.assertEqual(
                    (await client.get(path + "/document?v=1&page=0")).status, 200
                )
                self.assertEqual((await client.get(path + "/document?v=1")).status, 403)
                self.assertEqual(
                    (await client.get(path + "/document?v=2&page=0")).status, 409
                )
                await client.post("/api/logout", headers=headers)
                self.assertEqual((await client.get(path)).status, 401)
