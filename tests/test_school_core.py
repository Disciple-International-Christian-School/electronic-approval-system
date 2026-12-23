"""School-mode intake with a temporary database and fictional CORE responses."""

import os
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import pymupdf as pdf

from approval import core, identity, school_intake, school_roster
from approval.db import Issue, database, initialize


class SchoolCore(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"DICS_DEMO": "0", "DICS_DB": str(Path(tmp) / "school.db")}))
        initialize()
        with database(True) as con:
            con.executemany("INSERT INTO users(role,login,label) VALUES('staff',?,?)",
                            [(name, name) for name in ("teacher1", "teacher2", "manager", "principal")])
        school_roster.configure({
            "manager": "manager", "principal": "principal",
            "classes": {"G9-A": {"수학": "teacher1", "과학": "teacher2"},
                        "G9-B": {"수학": "teacher2", "과학": "teacher1"}},
        })
        self.profile = dict(student_no="2601", core_student_id=str(uuid4()), name="가상학생",
                            grade=9, section="A", class_label="G9-A")
        auth_id = str(uuid4())
        self.post = self.enterContext(patch.object(core, "post"))
        self.post.side_effect = [
            {"access_token": "session", "user": {"id": auth_id, "email": "2601@sp.dics.kr",
                                                 "email_confirmed_at": "confirmed"}},
            dict(student_no="2601", core_student_id=self.profile["core_student_id"],
                 auth_user_id=auth_id, name=self.profile["name"], grade=9),
        ]
        self.token = identity.authenticate("student", "2601", f"{secrets.randbelow(1000000):06d}", "127.0.0.1")
        self.user = identity.session(self.token)
        self.post.assert_called_with("/rest/v1/rpc/sat_my_student", {}, "session")
        self.post.side_effect = None
        self.post.return_value = self.profile

    def signed_scan(self):
        with pdf.open() as bundle:
            # First slot on the three-block sheet, last slot on the four-block sheet.
            for layout, y, activity_y in [("blocks", 307.5, 352), ("blocks-4", 646.75, 691)]:
                raw = school_intake.template(self.user, layout)
                with pdf.open(stream=raw, filetype="pdf") as doc:
                    page = doc[0]
                    page.draw_polyline([(173, 175), (182, 157), (195, 175), (208, 162)], width=2)
                    page.draw_circle((70, y), 3.6, color=None, fill=(0, 0, 0))
                    page.insert_text((252, activity_y), "Fictional activity")
                    bundle.insert_pdf(doc)
            return bundle.tobytes()

    def submit(self, raw):
        return school_intake.submit(self.user, "mixed", raw, "mixed.pdf", self.token, allow_queue=True)

    def test_invalid_lookup_waits_then_routes_once_for_current_class(self):
        raw = self.signed_scan()
        self.post.return_value = []
        held = self.submit(raw)
        self.assertEqual(held["verification"], "core")
        with database() as con:
            row = con.execute("SELECT raw,next_attempt FROM school_scan_queue").fetchone()
            self.assertEqual(row["raw"], raw)
            for table in ("docs", "approval_tasks", "outbox"):
                self.assertEqual(con.execute(f"SELECT count(*) FROM {table}").fetchone()[0], 0)

        self.post.return_value = dict(self.profile, section=[])
        school_intake.retry_due(row["next_attempt"])
        with database() as con:
            self.assertEqual(con.execute("SELECT reason FROM school_scan_queue").fetchone()[0], "core")
        self.post.return_value = dict(self.profile, section="B", class_label="G9-B")
        school_intake.retry_due(row["next_attempt"] + 120)
        receipt = self.submit(raw)
        with database() as con:
            self.assertEqual(list(map(tuple, con.execute("SELECT id,core_student_id FROM docs"))),
                             [(receipt["id"], self.profile["core_student_id"])])
            self.assertEqual(tuple(con.execute("SELECT classroom,grade,section FROM school_status").fetchone()),
                             ("G9-B", 9, "B"))
            tasks = con.execute("""SELECT t.subject,u.login FROM approval_tasks t JOIN users u ON u.id=t.uid
                                   WHERE t.state='pending' ORDER BY t.id""")
            self.assertEqual(list(map(tuple, tasks)), [("수학", "teacher2"), ("과학", "teacher1")])
            self.assertEqual(con.execute("SELECT COUNT(*) FROM outbox").fetchone()[0], 2)
            self.assertEqual(con.execute("SELECT body FROM scan_originals").fetchone()[0], raw)

    def test_no_active_student_or_different_owner_cannot_enter_retry_queue(self):
        raw = self.signed_scan()
        for profile, status in [(None, 400), (dict(self.profile, core_student_id=str(uuid4())), 403)]:
            self.post.return_value = profile
            with self.assertRaises(Issue) as caught:
                self.submit(raw)
            self.assertEqual(caught.exception.status, status)
        with database() as con:
            self.assertIsNone(con.execute("SELECT 1 FROM docs").fetchone())
            self.assertIsNone(con.execute("SELECT 1 FROM school_scan_queue").fetchone())
