import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from approval import db, flow, notifications, subjects
from tests.support import Fixture


class SchoolStorage(unittest.TestCase):
    def test_upgrading_v1_keeps_pending_legacy_request_actionable(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(
            os.environ, {"DICS_DB": str(Path(temp) / "old.sqlite3"), "DICS_DEMO": "1"}
        ):
            with sqlite3.connect(db.path()) as old:
                old.executescript(Path(db.__file__).with_name("schema.sql").read_text())
                old.execute("PRAGMA user_version=1")
                old.execute("CREATE TABLE installation (mode TEXT PRIMARY KEY)")
                old.execute("INSERT INTO installation VALUES('demo')")
                old.execute("INSERT INTO users(id,role,login,label) VALUES(1,'staff','teacher','Teacher')")
                old.execute("""INSERT INTO docs(id,code,title,status,step,since,created,updated,file,submitter,nonce)
                               VALUES(1,'OLD','Legacy','pending',1,1,1,1,X'01',1,'existing')""")
                old.execute("INSERT INTO steps VALUES(1,1,1)")
            db.initialize()
            db.initialize()
            with db.database() as con:
                self.assertEqual(con.execute("PRAGMA user_version").fetchone()[0], 2)
                self.assertFalse(flow.is_school(con, 1))
                self.assertEqual(con.execute("SELECT file FROM docs WHERE id=1").fetchone()[0], b'\x01')
            flow.decide({"id": 1, "role": "staff"}, 1, {"stamp": 1, "action": "approve"})
            with db.database() as con:
                self.assertEqual(flow.get(con, 1)["status"], "approved")
                self.assertFalse(con.execute("PRAGMA foreign_key_check").fetchall())

    def test_reminders_and_cancellation_are_separate_for_each_subject_of_one_teacher(self):
        fixture = Fixture()
        self.addCleanup(fixture.close)
        student = fixture.users["2601"]
        teacher = fixture.users["teacher"]
        lines = [
            dict(subject="수학", page=0, x0=.2, x1=.8, y0=.2, y1=.3),
            dict(subject="과학", page=0, x0=.2, x1=.8, y0=.4, y1=.5),
        ]
        with db.database(True) as con:
            doc = subjects.create(
                con, student, "two-subjects", student["id"], fixture.pdf(), "Example", lines,
                {"수학": teacher["id"], "과학": teacher["id"]},
                fixture.users["deputy"]["id"], fixture.users["principal"]["id"],
            )
            task_ids = [r[0] for r in con.execute(
                "SELECT id FROM approval_tasks WHERE doc=? AND kind='subject' ORDER BY id", (doc["id"],)
            )]
        t = doc["since"]
        delivered = []
        notifications.tick(delivered.append, lambda: t + 7199)
        self.assertCountEqual(
            [(j["step"], j["uid"], j["kind"]) for j in delivered],
            [(i, teacher["id"], "assigned") for i in task_ids],
        )
        notifications.schedule(t + 7200)
        subjects.act(teacher, doc["id"], {"task": task_ids[0], "version": 1, "action": "complete"})
        notifications.tick(delivered.append, lambda: t + 7201)
        notifications.tick(delivered.append, lambda: t + 7202)
        self.assertEqual([(j["step"], j["kind"]) for j in delivered[2:]], [(task_ids[1], "reminder")])
        with db.database() as con:
            reminders = con.execute(
                "SELECT step,state FROM outbox WHERE kind='reminder' AND doc=? ORDER BY step", (doc["id"],)
            ).fetchall()
        self.assertEqual([tuple(r) for r in reminders], [(task_ids[0], "cancelled"), (task_ids[1], "sent")])
