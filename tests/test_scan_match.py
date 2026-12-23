"""Roster-assisted corrections with fictional paper and private review."""

from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch
from uuid import uuid4

import pymupdf as pdf

from approval.__main__ import check_scan
from approval import identity, scan_match, school_form as form, school_intake as intake
from approval.db import Issue, database
from tests.support import Fixture
from tests.test_subject_paper import EMPTY, filled, photographed


class ScanMatchTests(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.close)
        self.fx.school()
        self.admin = self.fx.users["office"]
        self.student = self.fx.users["2601"]
        self.student["label"] = "Demo Student"
        with database(True) as con:
            con.execute("UPDATE users SET label='Demo Student' WHERE login='2601'")

    def hold(self, raw, filename="scan.pdf", user=None):
        receipt = intake.submit(user or self.admin, "test", raw, filename, allow_queue=True)
        self.assertEqual(receipt, {"verification": "review", "queue_id": receipt["queue_id"]})
        with database() as con:
            for table in ("docs", "approval_tasks", "outbox"):
                self.assertEqual(con.execute("SELECT count(*) FROM " + table).fetchone()[0], 0)
        return receipt["queue_id"]

    def test_fourth_block_partial_photo_verified_before_routing(self):
        raw = photographed(filled([EMPTY]*3 + [([(0,0,0), (0,1,0)], "Site", "Research")],
                                  number="261", four=True))
        key = self.hold(raw, "photo.jpg")
        for user in (self.student, self.fx.users["teacher"]):
            with self.assertRaises(Issue):
                intake.review_info(user, key)
            with self.assertRaises(Issue):
                intake.review_scan(user, key, {"op": "find_student", "number": "2601"})
        data = intake.review_info(self.admin, key)
        self.assertEqual(data["review"], ["0:3"])
        info = data["identity"]
        self.assertEqual((info["number"], info["name"]), ("261", "Demo Student"))
        self.assertEqual([c["number"] for c in info["candidates"]], ["2601"])
        choice = info["candidates"][0]
        self.assertNotIn(self.student["core_student_id"], str(info))
        with self.assertRaises(Issue):
            intake.review_scan(self.admin, key, {"student": choice})
        with self.assertRaises(Issue):
            intake.review_scan(self.admin, key, {"subjects": {"0:3": "과학"}})
        doc = intake.review_scan(self.admin, key, {"student": choice, "subjects": {"0:3": "과학"}})
        with database() as con:
            self.assertEqual(con.execute("SELECT owner FROM docs").fetchone()[0], self.student["id"])
            self.assertEqual(con.execute("SELECT uid FROM approval_tasks WHERE state='pending'").fetchone()[0],
                             self.fx.users["science"]["id"])
            self.assertEqual(con.execute("SELECT body FROM scan_originals WHERE doc=?", (doc["id"],)).fetchone()[0], raw)
            detail = json.loads(con.execute("SELECT detail FROM admin_log WHERE action='scan_correct'").fetchone()[0])
            self.assertEqual(detail["identity_field"], "number")
            self.assertNotIn("Demo", str(detail))
        with self.assertRaises(Issue):
            intake.review_scan(self.admin, key, {"student": choice})

    def test_first_visit_manual_number_requires_exact_name_and_fresh_core_id(self):
        raw = filled([([(0,0,0)], "", "Research")], number="261", name="New Student")
        with patch.object(identity, "lookup") as lookup:
            key = self.hold(raw)
            self.assertEqual(intake.review_info(self.admin, key)["identity"]["candidates"], [])
            def search(number):
                return intake.review_scan(self.admin, key, {"op": "find_student", "number": number})
            with self.assertRaises(Issue):
                search("9999")
            lookup.assert_not_called()
            lookup.return_value = (str(uuid4()), "Other Student", "2-1")
            with self.assertRaises(Issue):
                search("2601")
            current = (str(uuid4()), "New Student", "2-1")
            lookup.return_value = current
            choice = search("2601")
            lookup.assert_called_with("2601")
            lookup.return_value = (str(uuid4()), "New Student", "2-1")
            with self.assertRaises(Issue):
                intake.review_scan(self.admin, key, {"student": choice})
            lookup.side_effect = Issue("offline", 503)
            with self.assertRaises(Issue) as exc:
                intake.review_scan(self.admin, key, {"student": choice})
            self.assertEqual(exc.exception.status, 503)
            with database() as con:
                self.assertEqual(con.execute("SELECT reason FROM school_scan_queue").fetchone()[0], "identity")
                self.assertIsNone(con.execute("SELECT 1 FROM docs").fetchone())
            lookup.side_effect = None
            lookup.return_value = current
            intake.review_scan(self.admin, key, {"student": choice})
            with database() as con:
                self.assertEqual(con.execute("SELECT core_student_id FROM docs").fetchone()[0], current[0])

    def test_three_block_similar_name_cannot_redirect_a_valid_number(self):
        raw = filled([([(0,0,0)], "", "Study")], name="Demo Studenx")
        key = self.hold(raw)
        info = intake.review_info(self.admin, key)["identity"]
        self.assertEqual(info["field"], "name")
        self.assertFalse(info["search"])
        choice, = info["candidates"]
        for bad in [None, {}, dict(choice, number="2602"), dict(choice, version="changed")]:
            with self.assertRaises(Issue):
                intake.review_scan(self.admin, key, {"student": bad})
        with self.assertRaises(Issue):
            intake.review_scan(self.admin, key, {"op": "find_student", "number": "2602"})
        intake.review_scan(self.admin, key, {"student": choice})
        with database() as con:
            self.assertEqual(con.execute("SELECT owner FROM docs").fetchone()[0], self.student["id"])

    def test_korean_conflicts_and_multiple_pages(self):
        fields = [("2601", None, None)]
        with database(True) as con:
            con.execute("UPDATE users SET label='가상 학생' WHERE login='2601'")
            con.execute("UPDATE users SET label='가상학셍' WHERE login='2602'")
        with patch.object(form, "read_name") as read:
            read.return_value = "가상학생"
            self.assertFalse(scan_match.resolve(self.admin, fields, True).correction)
            for other in ("", "가상학셍", "다른이름"):
                read.return_value = other
                with self.assertRaises(Issue):
                    scan_match.resolve(self.admin, fields, True)
            for name in ("가상학", "가상학생가", "가상학샘"):
                read.return_value = name
                self.assertEqual(scan_match.resolve(self.admin, fields, True).correction, "name")
                for pages, queue in [(fields*2, True), (fields, False), (fields+[("2602",None,None)], True)]:
                    with self.assertRaises(Issue):
                        scan_match.resolve(self.admin, pages, queue)

    def test_partial_student_is_self_only_and_does_not_guess_between_namesakes(self):
        with database(True) as con:
            con.execute("UPDATE users SET label='Demo Student' WHERE login='2602'")
        fields = [("260", None, None)]
        with patch.object(form, "read_name", return_value="Demo Student"):
            match = scan_match.resolve(self.admin, fields, True)
            self.assertIsNone(match.profile)
            options = match.suggestions(1, "260")["candidates"]
            self.assertEqual([o["number"] for o in options], ["2601", "2602"])
            own = scan_match.resolve(self.student, fields, True)
            self.assertEqual(own.suggestions(1, "260")["candidates"], options[:1])
            with self.assertRaises(Issue):
                own.confirm(1, options[1])
            with self.assertRaises(Issue):
                scan_match.resolve(self.student, [("262", None, None)], True)
            self.assertEqual(scan_match.resolve(self.admin, [("2609",None,None)], True).correction, "number")
            with self.assertRaises(Issue):
                scan_match.resolve(self.admin, [("9909",None,None)], True)

    def test_offline_korean_scan_ignores_configured_database_and_core(self):
        folder = Path(self.fx.temp.name)
        path = folder / "rehearsal.jpg"
        configured = folder / "untouched.sqlite3"
        raw = filled([EMPTY]*3 + [([(0,0,0)], "Site", "Study")], name="", number="261", four=True)
        with pdf.open(stream=raw, filetype="pdf") as doc:
            doc[0].insert_text((213,218), "가상학생 가", fontname="korea", fontsize=14)
            path.write_bytes(photographed(doc.tobytes()))
        output = StringIO()
        with patch.dict(os.environ, DICS_DEMO="0", DICS_DB=str(configured)), patch("approval.core.post") as post:
            with redirect_stdout(output):
                check_scan(path)
            post.assert_not_called()
            self.assertFalse(configured.exists())
            self.assertEqual(os.getenv("DICS_DEMO"), "0")
            self.assertEqual(os.getenv("DICS_DB"), str(configured))
        self.assertIn("1쪽 4번 수학", output.getvalue())
        self.assertIn("가상 학생 후보 2601 가상학생 가", output.getvalue())
