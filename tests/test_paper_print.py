"""Fictional paper copies and signer-controlled ink. No production accounts or scans."""

import base64
import io
import unittest
from unittest.mock import patch

import pymupdf as pdf
from PIL import Image, ImageDraw

from approval import flow, paper_print, queries, school_admin, school_intake, signatures, subjects
from approval.db import Issue, database
from tests.support import Fixture
from tests.test_subject_paper import EMPTY, filled, photographed

MATH = ([(0,0,0)], "Site", "Plot the curve")
SCIENCE = ([(0,1,0)], "Lab", "Test the result")


def signature():
    image = Image.new("RGB", (300, 90), "white")
    ImageDraw.Draw(image).line([(18,70), (87,15), (148,75), (195,18), (240,69), (283,16)], "black", 6)
    stream = io.BytesIO()
    image.save(stream, "PNG")
    return {"op":"save", "confirmed":True, "ink":base64.b64encode(stream.getvalue()).decode()}


class PaperTests(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.close)
        self.fx.school()
        self.users = self.fx.users
        self.student = dict(self.users["2601"], label="Demo Student")
        self.admin = self.users["office"]
        self.teacher = self.users["teacher"]

    def submit(self, raw, nonce="scan", filename="scan.pdf"):
        self.doc = school_intake.submit(self.student, nonce, raw, filename, allow_queue=True)["id"]
        return self.doc

    def decide(self, subject, action="complete"):
        with database() as con:
            task = con.execute("SELECT * FROM approval_tasks WHERE doc=? AND (subject=? OR kind=?)",
                               (self.doc, subject, subject)).fetchone()
        teacher = next(u for u in self.users.values() if u["id"] == task["uid"])
        subjects.act(teacher, self.doc, {"task":task["id"], "version":task["version"],
                                          "action":action, "confirmed":True})

    def review(self, op):
        with database() as con:
            stamp = flow.get(con,self.doc)["stamp"]
        school_admin.review(self.admin, self.doc, {"op":op, "scope":"all", "stamp":stamp, "confirmed":True})

    def test_single_occupied_block_in_all_seven_positions(self):
        for count in (3,4):
            for slot in range(count):
                with self.subTest(count=count, slot=slot):
                    blocks = [EMPTY]*count
                    blocks[slot] = MATH
                    data = photographed(filled(blocks, four=count == 4))
                    doc = self.submit(data, str(count)+str(slot), "sample.jpg")
                    with database() as con:
                        self.assertEqual(list(map(tuple,con.execute(
                            "SELECT slots,slot,subject FROM paper_blocks WHERE doc=?", (doc,)))),
                            [(count, slot, "수학")])
                        self.assertEqual(con.execute(
                            "SELECT count(*) FROM approval_tasks WHERE kind='subject' AND doc=?", (doc,)).fetchone()[0], 1)

    def test_self_registration_and_bad_images(self):
        for actor in (self.student, self.admin):
            with self.assertRaises(Issue):
                signatures.account(actor, signature())
        for data in (dict(signature(),confirmed=False),dict(signature(),ink="!!"),
                     dict(signature(),ink=base64.b64encode(b"no image").decode())):
            with self.assertRaises(Issue):
                signatures.account(self.teacher, data)
        self.assertTrue(signatures.account(self.teacher, dict(signature(), uid=self.users["science"]["id"]))["registered"])
        self.assertFalse(signatures.account(self.users["science"])["registered"])
        self.assertNotIn("ink", signatures.account(self.teacher))

    def test_mixed_partial_decisions_current_ink_and_resets(self):
        with pdf.open() as bundle:
            for count, blocks in [(3,[EMPTY,MATH,SCIENCE]), (4,[EMPTY]*3 + [MATH])]:
                with pdf.open(stream=filled(blocks, four=count == 4), filetype="pdf") as sheet:
                    bundle.insert_pdf(sheet)
            raw = bundle.tobytes()
        self.submit(raw)
        signatures.account(self.teacher, signature())
        signatures.account(self.users["science"], signature())
        self.decide("수학")
        self.decide("과학", "reject")
        signatures.account(self.teacher, {"op":"remove", "confirmed":True})
        with database() as con:
            self.assertEqual(con.execute("SELECT count(*) FROM subject_signatures WHERE ink IS NOT NULL").fetchone()[0],1)
            self.assertEqual(con.execute("SELECT body FROM scan_originals").fetchone()[0],raw)
        body, info = paper_print.paper_file(self.student, self.doc)
        self.assertEqual(info["status"],"pending")
        with pdf.open(stream=body, filetype="pdf") as document:
            self.assertEqual(len(document),2)
            for page, count, slot in [(document[0],4,0), (document[1],3,0)]:
                self.assertEqual(len(page.get_images()),1)
                self.assertGreater(self.ink(page, count, slot), 200)
            self.assertEqual(self.ink(document[0],4,1),0)
        self.decide("manager", "reject")
        body, info = paper_print.paper_file(self.student,self.doc)
        self.assertEqual(info["status"],"rejected")
        with pdf.open(stream=body,filetype="pdf") as doc:
            self.assertGreater(self.ink(doc[0],4,0),200)
        self.review("reset")
        body, _ = paper_print.paper_file(self.student,self.doc)
        with pdf.open(stream=body,filetype="pdf") as doc:
            self.assertEqual(self.ink(doc[0],4,0),0)
            self.assertEqual(self.ink(doc[1],3,0),0)
        with database() as con:
            self.assertEqual(con.execute("SELECT count(*) FROM subject_signatures").fetchone()[0],1)

    def ink(self, page, count, slot):
        x = 535.8 - 62*(count-slot)
        crop = (x+3, 91, x+59, 116)
        pix = page.get_pixmap(matrix=pdf.Matrix(2,2), clip=crop, colorspace=pdf.csGRAY)
        return sum(v<120 for v in pix.samples)

    def test_pre_migration_mapping_and_no_retroactive_signature(self):
        self.submit(filled([EMPTY,EMPTY,EMPTY,MATH],four=True))
        self.decide("수학")
        signatures.account(self.teacher,signature())
        with database(True) as con:
            con.execute("DELETE FROM paper_blocks")
            self.assertIsNone(con.execute("SELECT ink FROM subject_signatures").fetchone()[0])
        with patch.object(paper_print, "grid", wraps=paper_print.grid) as draw:
            paper_print.paper_file(self.admin,self.doc)
            self.assertEqual(draw.call_args.args[1], ["4번 수학", "담당교사", "교 장"])
            self.assertIsNone(draw.call_args.args[2][0]["ink"])

    def test_permission_withdrawal_and_concurrent_change(self):
        self.submit(filled([MATH]))
        for u in (self.users["2602"], self.users["science"]):
            with self.assertRaises(Issue):
                paper_print.paper_file(u,self.doc)
        original = paper_print.compose
        def update(*args):
            self.decide("수학")
            return original(*args)
        with patch.object(paper_print,"compose",side_effect=update), self.assertRaises(Issue) as caught:
            paper_print.paper_file(self.student,self.doc)
        self.assertEqual(caught.exception.status,409)
        self.review("withdraw")
        with self.assertRaises(Issue):
            paper_print.paper_file(self.student,self.doc)

    def test_final_pdf_keeps_only_current_signature_and_expires(self):
        self.submit(filled([EMPTY, MATH]))
        signatures.account(self.teacher, signature())
        self.decide("수학")
        self.decide("manager")
        self.decide("principal")
        body, code = queries.final_file(self.admin,self.doc)
        with pdf.open(stream=body, filetype="pdf") as doc:
            self.assertGreater(self.ink(doc[0],3,0),200)
            self.assertIn(code,doc[-1].get_text())
        with database(True) as con:
            con.execute("UPDATE school_status SET approved_at=1 WHERE doc=?", (self.doc,))
        with self.assertRaises(Issue):
            paper_print.paper_file(self.student,self.doc)

    def test_signed_scan_cannot_supply_its_own_online_ink(self):
        with pdf.open(stream=filled([MATH]),filetype="pdf") as source:
            source[0].draw_rect((212,89,264,110),fill=(0,0,0))
            self.submit(source.tobytes())
        self.decide("수학","reject")
        body, info = paper_print.paper_file(self.student,self.doc)
        self.assertEqual(info["status"], "rejected")
        with pdf.open(stream=body,filetype="pdf") as doc:
            self.assertEqual(self.ink(doc[0],3,0),0)

    def test_right_aligned_cells_follow_distinct_subjects_and_fixed_roles(self):
        names = ["수학", "과학", "역사", "한국사"]
        keys = [("subject", name) for name in names] + [("manager",""), ("principal","")]
        tasks = {key: {"kind":key[0], "state":"pending"} for key in keys}
        for count in range(1, 5):
            with self.subTest(count=count), pdf.open() as doc:
                page = doc.new_page()
                paper_print.approval_grid(page, names[:count], tasks)
                self.assertEqual(len(page.search_for("과목담당")), count)
                self.assertEqual(len(page.search_for("담당교사")), 1)
                self.assertEqual(len(page.search_for("교 장")), 1)
                self.assertAlmostEqual(page.get_drawings()[0]["rect"].x1,535.8,places=2)
        with pdf.open() as doc:
            page = doc.new_page()
            paper_print.approval_grid(page, [None,"수학",None,"수학"], tasks)
            self.assertEqual(len(page.search_for("과목담당")), 1)
            self.assertIn("2,4번", page.get_text())

    def test_long_subject_and_signer_fit_the_printable_width(self):
        names = ["수학", "Capstone Project", "과학", "한국사"]
        keys = [("subject", n) for n in names] + [("manager", ""), ("principal", "")]
        tasks = {k: dict(kind=k[0], state="pending") for k in keys}
        tasks[keys[1]].update(state="approved", action="approve", signer="Demo Teacher",
                              finished=1700000000, ink=None)
        with pdf.open() as doc:
            page = doc.new_page()
            paper_print.approval_grid(page, names, tasks)
            box = page.get_drawings()[0]["rect"]
            self.assertGreaterEqual(box.x0, paper_print.LEFT-.01)
            self.assertAlmostEqual(box.x1, paper_print.RIGHT, places=2)
            spans = [s for b in page.get_text("dict")["blocks"] for line in b["lines"] for s in line["spans"]]
            for word, size in [("Capstone Project", 8.4), ("Demo Teacher", 7.5)]:
                span = next(s for s in spans if word in s["text"])
                self.assertGreaterEqual(span["size"], size)
                self.assertTrue(box.contains(pdf.Rect(span["bbox"])))
            for task in tasks.values():
                task.update(state="approved", action="approve", signer="Very Long Fictional Teacher Name")
            widths = paper_print.column_widths(names + list(paper_print.ROLES), list(tasks.values()))
            self.assertAlmostEqual(sum(widths)+paper_print.SIDE, paper_print.RIGHT-paper_print.LEFT)
            self.assertGreaterEqual(min(widths), paper_print.CELL)

    def test_stage_ink_depends_on_consent_and_current_approval(self):
        self.submit(filled([EMPTY,MATH]))
        for login in ("deputy","principal"):
            signatures.account(self.users[login], dict(signature(), all_stages=True))
        self.decide("수학")
        self.decide("manager")
        body, _ = paper_print.paper_file(self.student,self.doc)
        with pdf.open(stream=body,filetype="pdf") as doc:
            self.assertGreater(self.ink(doc[0],3,1),200)
            self.assertEqual(self.ink(doc[0],3,2),0)
        self.decide("principal")
        body, _ = paper_print.paper_file(self.student,self.doc)
        with pdf.open(stream=body,filetype="pdf") as doc:
            self.assertGreater(self.ink(doc[0],3,2),200)
        self.review("reset")
        body, _ = paper_print.paper_file(self.student,self.doc)
        with pdf.open(stream=body,filetype="pdf") as doc:
            self.assertEqual(self.ink(doc[0],3,1),0)
            self.assertEqual(self.ink(doc[0],3,2),0)
        signatures.account(self.users["deputy"],signature())
        self.decide("수학")
        self.decide("manager")
        with database() as con:
            row = con.execute("""SELECT s.ink FROM approval_tasks t JOIN subject_signatures s
                               ON t.event_id=s.event_id WHERE t.kind='manager'""").fetchone()
            self.assertIsNone(row[0])
