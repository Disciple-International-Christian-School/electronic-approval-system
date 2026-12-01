import os
import sqlite3
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import pymupdf as pdf

from approval import admin, core, flow, identity, notifications, queries, scans
from approval.__main__ import backup
from approval.db import Issue, database, initialize, now
from tests.support import Fixture


class Workflow(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()
        self.addCleanup(self.f.close)
        self.u = self.f.users
        self.scan = scans.scan(self.f.pdf(), "scan.pdf")

    def submit(self, scan=None, person="2601", nonce="once"):
        return flow.submit(self.u[person], nonce, scan or self.scan)

    def decision(self, person, doc, action, reason=""):
        flow.decide(
            self.u[person],
            doc["id"],
            {"action": action, "reason": reason, "stamp": doc["stamp"]},
        )
        with database() as con:
            return flow.get(con, doc["id"])

    def test_auto_routing_privacy_and_idempotent_submission(self):
        d = self.submit()
        self.assertEqual((d["status"], d["step"]), ("pending", 1))
        self.assertEqual(d["id"], self.submit()["id"])
        board = queries.board("", "", 0)
        self.assertEqual(board["items"], [{"code": d["code"], "status": "pending"}])
        with database() as con:
            self.assertEqual(
                con.execute("SELECT core_student_id FROM docs").fetchone()[0],
                self.u["2601"]["core_student_id"],
            )
            self.assertEqual(
                con.execute("SELECT count(*) FROM outbox").fetchone()[0], 1
            )
        for person in ("2602", "principal", "deputy"):
            with self.assertRaises(Issue):
                queries.detail(self.u[person], d["id"])
        with self.assertRaises(Issue):
            self.decision("office", d, "approve")
        with self.assertRaises(Issue):
            self.decision("teacher", d, "revise", " ")

    def test_ambiguous_route_or_number_does_not_deliver(self):
        admin.save_route(self.u["office"], dict(self.f.route, name="중복 양식"))
        self.assertEqual(self.submit()["status"], "submitted")
        d = self.submit((self.scan[0], "scan", "", ["2602"]), "2601", "mismatch")
        with self.assertRaises(Issue):
            flow.manual(
                self.u["office"],
                d["id"],
                {"stamp": d["stamp"], "student": "2602", "route": 1},
            )
        flow.manual(
            self.u["office"],
            d["id"],
            {"stamp": d["stamp"], "student": "2601", "route": 1},
        )
        with database() as con:
            self.assertEqual(
                con.execute("SELECT count(*) FROM outbox").fetchone()[0], 1
            )

    def test_office_scanned_resolves_uuid_and_unknown_is_private(self):
        d = self.submit(person="office")
        self.assertEqual(d["owner"], self.u["2601"]["id"])
        unknown = self.submit((self.scan[0], "scan", "", ["9999"]), "office", "unknown")
        self.assertEqual((unknown["owner"], unknown["status"]), (None, "submitted"))
        with self.assertRaises(Issue):
            queries.detail(self.u["2601"], unknown["id"])

    def test_revision_rolls_back_to_first_stage_and_keeps_only_latest_file(self):
        d = self.decision("teacher", self.submit(), "approve")
        d = self.decision("principal", d, "revise", "운영 시간 보완")
        self.assertEqual(
            queries.detail(self.u["2601"], d["id"])["events"][0]["reason"],
            "운영 시간 보완",
        )
        marks = [
            {"page": 0, "kind": "strike", "x": 0.1, "end": 0.4, "y": 0.2},
            {"page": 0, "kind": "text", "x": 0.1, "y": 0.3, "text": "수정"},
        ]
        body = scans.annotate(self.scan[0], marks)
        flow.revised(self.u["2601"], d["id"], {"stamp": d["stamp"]}, body, "markup")
        detail = queries.detail(self.u["teacher"], d["id"])
        self.assertEqual(
            (detail["rev"], detail["step"], detail["code"]), (2, 1, d["code"])
        )
        self.assertEqual(len(detail["versions"]), 2)
        with database() as con:
            self.assertEqual(con.execute("SELECT file FROM docs").fetchone()[0], body)
            with self.assertRaises(sqlite3.IntegrityError):
                con.execute("DELETE FROM events")
        d = self.decision("teacher", detail, "approve")
        d = self.decision("principal", d, "approve")
        self.assertEqual(d["status"], "approved")
        bundle, _ = queries.final_file(self.u["teacher"], d["id"])
        with pdf.open(stream=bundle, filetype="pdf") as result:
            self.assertGreater(len(result), 1)
        with self.assertRaises(Issue):
            queries.final_file(self.u["2601"], d["id"])

    def test_staff_intake_name_mismatch_never_discloses_to_recognized_number(self):
        result = (self.scan[0], "Computer Lab", "성명: 다른 가상 학생", ["2601"])
        d = self.submit(result, "office", "name-mismatch")
        self.assertIsNone(d["owner"])
        self.assertEqual(d["status"], "submitted")
        with self.assertRaises(Issue):
            queries.detail(self.u["2601"], d["id"])

    def test_overdue_filter_only_includes_waiting_cases(self):
        d = self.submit()
        with database(True) as con:
            con.execute("UPDATE docs SET since=? WHERE id=?", (now() - 7201, d["id"]))
        self.assertEqual(
            queries.list_docs(self.u["office"], "", "overdue", 0)["total"], 1
        )
        self.decision("teacher", d, "reject", "가상 사유")
        self.assertEqual(
            queries.list_docs(self.u["office"], "", "overdue", 0)["total"], 0
        )

    def test_reject_stops_and_resubmit_after_rejection(self):
        d = self.decision("teacher", self.submit(), "reject", "다시 확인")
        self.assertEqual(d["status"], "rejected")
        with database() as con:
            self.assertEqual(
                con.execute(
                    "SELECT count(*) FROM outbox WHERE state='queued'"
                ).fetchone()[0],
                0,
            )
        body = scans.scan(self.f.pdf(title="Computer Lab revised"), "rev.pdf")[0]
        flow.revised(
            self.u["2601"], d["id"], {"stamp": d["stamp"]}, body, "replacement"
        )
        self.assertEqual(queries.detail(self.u["teacher"], d["id"])["rev"], 2)

    def test_concurrent_decision_only_one_commits(self):
        d = self.submit()
        barrier = threading.Barrier(2)

        def click(_):
            barrier.wait()
            try:
                self.decision("teacher", d, "approve")
                return True
            except Issue:
                return False

        with ThreadPoolExecutor(2) as ex:
            self.assertEqual(sum(ex.map(click, range(2))), 1)
        with database() as con:
            self.assertEqual(
                con.execute(
                    "SELECT count(*) FROM events WHERE action='approve'"
                ).fetchone()[0],
                1,
            )

    def test_atomic_transition_if_outbox_enqueue_fails(self):
        d = self.submit()
        with patch.object(
            flow, "queue", side_effect=RuntimeError("simulated")
        ), self.assertRaises(RuntimeError):
            self.decision("teacher", d, "approve")
        fresh = queries.detail(self.u["teacher"], d["id"])
        self.assertEqual((fresh["stamp"], fresh["step"]), (d["stamp"], 1))
        self.assertEqual(len(fresh["events"]), 2)

    def test_existing_route_snapshot_stays_after_template_edit(self):
        d = self.submit()
        admin.save_route(
            self.u["office"], dict(self.f.route, id=1, steps=[self.u["deputy"]["id"]])
        )
        self.assertTrue(queries.detail(self.u["teacher"], d["id"])["can_decide"])
        new = self.submit(nonce="new")
        self.assertTrue(queries.detail(self.u["deputy"], new["id"])["can_decide"])

    def test_reminder_boundary_retry_and_stale_jobs(self):
        d = self.submit()
        t = d["since"]
        sent = []
        notifications.tick(sent.append, lambda: t + 7199)
        self.assertEqual([j["kind"] for j in sent], ["assigned"])
        notifications.tick(sent.append, lambda: t + 7200)
        notifications.tick(sent.append, lambda: t + 7210)
        self.assertEqual([j["kind"] for j in sent], ["assigned", "reminder"])
        self.decision("teacher", d, "approve")

        def fail(job):
            raise OSError()

        notifications.tick(fail, lambda: t + 7220)
        with database() as con:
            row = con.execute(
                "SELECT state,attempts FROM outbox WHERE step=2 AND kind='assigned'"
            ).fetchone()
            self.assertEqual(tuple(row), ("queued", 1))
        notifications.tick(sent.append, lambda: t + 7290)
        self.assertTrue(any(j["uid"] == self.u["principal"]["id"] for j in sent))

    def test_delegation_off_expiry_and_actual_actor(self):
        d = self.submit()
        t = now()
        g = {
            "principal": self.u["teacher"]["id"],
            "deputy": self.u["deputy"]["id"],
            "starts": t - 1,
            "ends": t + 600,
            "reason": "장기 부재",
            "authority": "테스트 문서",
        }
        with self.assertRaises(Issue):
            admin.grant(self.u["office"], g)
        with patch.dict(os.environ, {"DICS_DELEGATION": "1"}):
            admin.grant(self.u["office"], g)
            with self.assertRaises(Issue):
                admin.grant(self.u["office"], g)
            with patch.object(flow, "now", return_value=t + 600):
                with self.assertRaises(Issue):
                    queries.detail(self.u["deputy"], d["id"])
            self.decision("deputy", d, "approve")
            info = queries.detail(self.u["office"], d["id"])["events"][0]
            self.assertEqual(
                (info["actor"], info["principal"], info["delegation"]),
                ("deputy", "teacher", 1),
            )
            admin.grant(self.u["office"], {"revoke": 1})

    def test_uuid_renumber_and_number_reuse_isolation(self):
        d = self.submit()
        a = self.u["2601"]
        with database(True) as con:
            self.assertEqual(
                identity.remember(con, "2701", a["core_student_id"]), a["id"]
            )
            new = identity.remember(con, "2601", str(uuid4()))
        with self.assertRaises(Issue):
            queries.detail({"role": "student", "id": new}, d["id"])
        self.assertEqual(queries.detail(a, d["id"])["id"], d["id"])

    def test_backup_reopens_with_files_audit_and_pending_deliveries(self):
        self.submit()
        dest = Path(self.f.temp.name) / "backup.db"
        backup(dest)
        with sqlite3.connect(dest) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(db.execute("SELECT count(*) FROM events").fetchone()[0], 2)
            self.assertGreater(
                len(db.execute("SELECT file FROM docs").fetchone()[0]), 100
            )
            self.assertEqual(
                db.execute("SELECT state FROM outbox").fetchone()[0], "queued"
            )
        with self.assertRaises(FileExistsError):
            backup(dest)
        with patch.dict(os.environ, {"DICS_DEMO": "0"}), self.assertRaises(
            RuntimeError
        ):
            initialize()

    def test_core_supabase_contract_and_fail_closed(self):
        number = "2601"
        auth = str(uuid4())
        canonical = str(uuid4())

        def remote(path, data, bearer=None, service=False):
            if path.startswith("/auth/"):
                self.assertEqual(data["email"], number + "@sp.dics.kr")
                return {
                    "access_token": "session",
                    "user": {
                        "id": auth,
                        "email": data["email"],
                        "email_confirmed_at": "time",
                    },
                }
            self.assertEqual((data, bearer), ({}, "session"))
            return {
                "student_no": number,
                "auth_user_id": auth,
                "core_student_id": canonical,
            }

        with patch.object(core, "post", side_effect=remote):
            self.assertEqual(core.student(number, self.f.pin), (canonical, ""))
        with patch.object(
            core, "sign_in", return_value=("session", auth)
        ), patch.object(core, "post", return_value=None), self.assertRaises(Issue):
            core.student(number, self.f.pin)

    def test_file_validation_and_pagination(self):
        with self.assertRaises(Issue):
            scans.scan(b"invalid", "x.png")
        body = scans.scan(self.f.pdf(pages=2), "scan.pdf")[0]
        self.assertTrue(scans.page_image(body, 1).startswith(b"\x89PNG"))
        with self.assertRaises(Issue):
            scans.page_image(body, 2)
        with self.assertRaises(Issue):
            scans.annotate(
                body, [{"kind": "text", "text": "x", "page": 0, "x": 1, "y": 0}]
            )
