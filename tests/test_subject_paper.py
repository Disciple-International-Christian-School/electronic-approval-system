"""Exercise both distributed A4 masters, including raster-only phone-like scans."""

import io
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
import pymupdf as pdf
from PIL import Image

from approval import queries, school_intake as intake, school_roster, subjects
from approval.db import Issue, database
from tests.support import Fixture


def filled(slots, *, four=False, number="2601", name="Demo Student", signed=True):
    # Mark the real blanks at independently measured positions.
    forms = Path(__file__).resolve().parents[1] / "approval" / "forms"
    if four:
        master = forms / "subject-blocks-4.pdf"
        pitch, bubble, spacing, site_y, activity_y = 114.825, 234.5, 13.75, 227, 291
    else:
        master = forms / "subject-blocks.pdf"
        pitch, bubble, spacing, site_y, activity_y = 153.1, 253.5, 15, 230, 293
    with pdf.open(master) as doc:
        p = doc[0]
        p.insert_text((105, 218), number, fontsize=14)
        p.insert_text((213, 218), name, fontsize=14)
        if signed:
            p.draw_polyline([(176, 172), (183, 155), (194, 179), (204, 162), (217, 173)],
                            color=(0, 0, 0), width=1.8)
        for i, (choices, site, activity) in enumerate(slots):
            offset = 54 + i * pitch
            for column, row, shade in choices:
                p.draw_circle(((70, 159.2)[column], bubble + spacing*row + offset), 3.5,
                              fill=(shade,)*3, color=None)
            if site:
                p.insert_text((296, site_y + offset), site, fontsize=12)
            if activity:
                p.insert_text((251, activity_y + offset), activity, fontsize=12)
        return doc.tobytes()


EMPTY = ([], "", "")


def photographed(raw):
    with pdf.open(stream=raw, filetype="pdf") as doc:
        pix = doc[0].get_pixmap(matrix=pdf.Matrix(1.8, 1.8), colorspace=pdf.csGRAY)
    gray = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width)
    h, w = gray.shape
    corners = np.float32([(0, 0), (w-1, 0), (w-1, h-1), (0, h-1)])
    destination = np.float32([(53, 45), (w-12, 70), (w-33, h-32), (16, h-74)])
    gray = cv2.warpPerspective(gray, cv2.getPerspectiveTransform(corners, destination),
                               (w, h), borderValue=255)
    gray = (gray * np.linspace(.85, 1, w)).astype(np.uint8)
    out = io.BytesIO()
    Image.fromarray(gray).save(out, "JPEG", quality=82)
    return out.getvalue()


class SubjectPaperTests(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.close)
        self.fx.school()
        self.student = dict(self.fx.users["2601"], label="Demo Student")
        self.admin = self.fx.users["office"]

    def submit(self, raw, filename="scan.pdf", **kwargs):
        return intake.submit(self.student, "upload", raw, filename, **kwargs)

    def test_photographed_sites_and_activities_route_to_their_teachers(self):
        scan = photographed(filled([([(0, 0, 0)], "Math site", "Plot a function"), EMPTY,
                                    ([(0, 1, 0)], "Science site", "Check results")]))
        with patch("approval.identity.lookup", return_value=(self.student["core_student_id"], "Demo Student", "2-1")):
            doc = intake.submit(self.admin, "photo", scan, "lobby.jpg", allow_queue=True)
            self.assertEqual(intake.submit(self.admin, "photo", scan, "lobby.jpg")["id"], doc["id"])
        with database() as con:
            tasks = dict(con.execute("SELECT subject,uid FROM approval_tasks WHERE doc=? AND kind='subject'", (doc["id"],)))
            self.assertEqual(tasks, {"수학": self.fx.users["teacher"]["id"], "과학": self.fx.users["science"]["id"]})
            rows = list(con.execute("SELECT subject,page,x0,x1,y0,y1 FROM approval_lines WHERE doc=? ORDER BY id", (doc["id"],)))
            self.assertEqual([r["subject"] for r in rows], ["수학", "수학", "과학", "과학"])
            for r, y in zip(rows, [225, 288, 531, 594]):
                self.assertEqual(r["page"], 0)
                self.assertLess(r["x0"], 300/595)
                self.assertGreater(r["x1"], 510/595)
                self.assertLess(r["y0"], y/842)
                self.assertGreater(r["y1"], y/842)
            self.assertEqual(con.execute("SELECT body FROM scan_originals WHERE doc=?", (doc["id"],)).fetchone()[0], scan)

        for name, login, action in [("수학", "teacher", "complete"), ("과학", "science", "reject")]:
            with database() as con:
                task = con.execute("SELECT id,version FROM approval_tasks WHERE doc=? AND subject=?",
                                   (doc["id"], name)).fetchone()
            subjects.act(self.fx.users[login], doc["id"], dict(task=task["id"], version=task["version"],
                                                                action=action, confirmed=True))
        projection = queries.detail(self.fx.users["deputy"], doc["id"])["school"]
        self.assertEqual([line["cancelled"] for line in projection["lines"]], [False, False, True, True])
        self.assertEqual(projection["tasks"][0]["kind"], "manager")

    def test_multiple_faint_and_missing_marks_need_one_decision_per_block(self):
        scan = filled([([(0, 0, 0), (0, 1, 0)], "Left website", "Activity one"),
                       ([(0, 0, .76)], "", "Activity two"), ([], "", "Activity three")])
        held = self.submit(scan, allow_queue=True)
        self.assertEqual(held["verification"], "review")
        key = held["queue_id"]
        info = intake.review_info(self.admin, key)
        self.assertEqual(info["review"], ["0:0", "0:1", "0:2"])
        self.assertTrue(all(r["subject"] == "" for r in info["lines"]))
        # The signed-in student's label used on retry comes from the stored school account.
        with database(True) as con:
            con.execute("UPDATE users SET label='Demo Student' WHERE id=?", (self.student["id"],))
        doc = intake.review_scan(self.admin, key, {"subjects":{"0:0":"과학", "0:1":"수학", "0:2":"과학"}})
        with database() as con:
            self.assertEqual([r[0] for r in con.execute(
                "SELECT subject FROM approval_lines WHERE doc=? ORDER BY id", (doc["id"],))],
                ["과학", "과학", "수학", "과학"])

    def test_all_printed_choices_including_other_and_capstone(self):
        printed = ["수학", "과학", "역사", "한국사", "중국어", "Capstone Project",
                   "대회준비", "토플", "SAT", "AP", "신앙", "기타"]
        school_roster.configure({"students":{"2601":"2-1"}, "classes":{"2-1":dict.fromkeys(reversed(printed), "teacher")},
                                 "manager":"deputy", "principal":"principal"})
        with pdf.open() as bundle:
            for first in range(0, 12, 3):
                slots = [([(j//6, j%6, 0)], "", "Research") for j in range(first, first+3)]
                with pdf.open(stream=filled(slots), filetype="pdf") as leaf:
                    bundle.insert_pdf(leaf)
            doc = self.submit(bundle.tobytes())
        with database() as con:
            rows = con.execute("SELECT subject,page FROM approval_lines WHERE doc=? ORDER BY id", (doc["id"],))
            self.assertEqual([tuple(r) for r in rows], [(s, j//3) for j,s in enumerate(printed)])

    def test_mixed_pages_read_all_four_slots_and_skip_empty_blocks(self):
        printed = ["수학", "과학", "역사", "한국사", "중국어", "Capstone Project",
                   "대회준비", "토플", "SAT", "AP", "신앙", "기타"]
        school_roster.configure({"students": {"2601": "2-1"}, "classes": {"2-1": dict.fromkeys(printed, "teacher")},
                                 "manager": "deputy", "principal": "principal"})
        with pdf.open() as bundle:
            with pdf.open(stream=filled([EMPTY, EMPTY, ([(0, 1, 0)], "", "Warm up")])) as page:
                bundle.insert_pdf(page)
            for first in range(0, 12, 4):
                slots = [([(j // 6, j % 6, 0)], "", "Research") for j in range(first, first + 4)]
                with pdf.open(stream=filled(slots, four=True)) as page:
                    bundle.insert_pdf(page)
            doc = self.submit(bundle.tobytes())
        with database() as con:
            rows = con.execute("SELECT subject,page FROM approval_lines WHERE doc=? ORDER BY id", (doc["id"],))
            self.assertEqual([tuple(r) for r in rows],
                             [("과학", 0)] + [(subject, 1 + j // 4) for j, subject in enumerate(printed)])

    def test_fourth_block_photo_corrects_only_its_own_marks_and_routes_both_lines(self):
        scan = photographed(filled([EMPTY, EMPTY, EMPTY,
                                    ([(0, 0, 0), (0, 1, 0)], "Science site", "Draw a graph")], four=True))
        with patch("approval.identity.lookup", return_value=(self.student["core_student_id"], "Demo Student", "2-1")):
            held = intake.submit(self.admin, "fourth", scan, "scan.jpg", allow_queue=True)
            key = held["queue_id"]
            self.assertEqual(intake.review_info(self.admin, key)["review"], ["0:3"])
            doc = intake.review_scan(self.admin, key, {"subjects": {"0:3": "과학"}})
        with database() as con:
            lines = con.execute("SELECT subject,y0,y1 FROM approval_lines WHERE doc=? ORDER BY id",
                                (doc["id"],)).fetchall()
            self.assertEqual([line["subject"] for line in lines], ["과학", "과학"])
            for line, y in zip(lines, [567, 631]):
                self.assertLess(line["y0"], y / 842)
                self.assertGreater(line["y1"], y / 842)
            task = con.execute("SELECT uid FROM approval_tasks WHERE doc=? AND kind='subject'", (doc["id"],)).fetchone()
            self.assertEqual(task["uid"], self.fx.users["science"]["id"])

    def test_fourth_block_with_site_only_requires_an_activity(self):
        scan = filled([EMPTY, EMPTY, EMPTY, ([(0, 0, 0)], "Math site", "")], four=True)
        with self.assertRaisesRegex(Issue, "4번의 활동"):
            self.submit(scan, allow_queue=True)

    def test_sites_stay_with_their_block_when_the_same_subject_is_repeated(self):
        raw = filled([([(0,0,0)], "First site", "First activity"),
                      ([(0,0,0)], "Second site", "Second activity")])
        doc_id = self.submit(raw)["id"]
        def decide(login, action, **kwargs):
            detail = queries.detail(self.fx.users[login], doc_id)["school"]
            self.assertEqual(len(detail["tasks"]), 1)
            task = detail["tasks"][0]
            return subjects.act(self.fx.users[login], doc_id,
                                dict(task=task["id"], version=task["version"], action=action, **kwargs))
        decide("teacher", "complete")
        lines = queries.detail(self.fx.users["deputy"], doc_id)["school"]["lines"]
        decide("deputy", "complete", marks=[subjects._whole_line(lines[1])])
        remaining = queries.detail(self.fx.users["principal"], doc_id)["school"]["lines"]
        self.assertEqual([line["cancelled"] for line in remaining], [True, True, False, False])
        result = decide("principal", "complete", marks=[subjects._whole_line(remaining[3])])
        self.assertTrue(result["confirmation"])

    def test_unsigned_unassigned_blank_activity_and_mismatched_identity(self):
        slots = [([(0, 0, 0)], "Site", "Research")]
        for raw, reason in [(filled(slots,signed=False), "서명"), (filled(slots,name="Different Person"), "이름"),
                            (filled(slots,number="2602"), "학번"), (filled([([(1,5,0)], "", "Extra")]), "배정표"),
                            (filled([([(0,0,0)], "Site", "")]), "활동"), (filled([EMPTY]), "활동")]:
            with self.subTest(reason=reason), self.assertRaisesRegex(Issue, reason):
                self.submit(raw, allow_queue=True)
        with database() as con:
            self.assertEqual(con.execute("SELECT count(*) FROM docs").fetchone()[0], 0)

    def test_swapped_similar_printed_names_do_not_route_the_wrong_teacher(self):
        with pdf.open(stream=filled([([(0,0,0)], "", "Activity")]), filetype="pdf") as doc:
            pix = doc[0].get_pixmap(matrix=pdf.Matrix(2, 2), colorspace=pdf.csGRAY)
        page = Image.frombytes("L", (pix.width, pix.height), pix.samples)
        math_box, science_box = (151, 602, 216, 628), (151, 632, 216, 658)
        math, science = page.crop(math_box), page.crop(science_box)
        page.paste(science, math_box)
        page.paste(math, science_box)
        out = io.BytesIO()
        page.save(out, format="PNG")
        with self.assertRaisesRegex(Issue, "스캔"):
            self.submit(out.getvalue(), "changed.png", allow_queue=True)

    def test_missing_labels_in_unused_fourth_block_cannot_fall_back_to_three(self):
        raw = filled([([(0, 0, 0)], "", "Activity")], four=True)
        with pdf.open(stream=raw, filetype="pdf") as doc:
            doc[0].draw_rect((75, 625, 102, 640), fill=(1, 1, 1), color=None)
            with self.assertRaisesRegex(Issue, "스캔"):
                self.submit(doc.tobytes(), allow_queue=True)

    def test_matching_grid_with_an_erased_subject_label_is_rejected(self):
        with pdf.open(stream=filled([([(0,0,0)], "", "Activity")]), filetype="pdf") as doc:
            doc[0].draw_rect((75,302,100,315), fill=(1,1,1), color=None)
            with self.assertRaisesRegex(Issue, "스캔"):
                self.submit(doc.tobytes(), allow_queue=True)
