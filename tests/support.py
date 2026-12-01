import os
import secrets
import tempfile
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import pymupdf as pdf

from approval import admin
from approval.db import database, hashed, initialize


class Fixture:
    def __init__(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(
            os.environ,
            {
                "DICS_DB": str(Path(self.temp.name) / "db"),
                "DICS_DEMO": "1",
                "DICS_DELEGATION": "0",
            },
        )
        self.env.start()
        initialize()
        self.users = {}
        self.secret = secrets.token_urlsafe(16)
        self.pin = str(100000 + secrets.randbelow(900000))
        with database(True) as con:
            for role, login in [
                ("admin", "office"),
                ("student", "2601"),
                ("student", "2602"),
                ("staff", "teacher"),
                ("staff", "science"),
                ("staff", "principal"),
                ("staff", "deputy"),
            ]:
                core_id = str(uuid4()) if role == "student" else None
                uid = con.execute(
                    "INSERT INTO users(role,login,label,password,core_student_id,email) VALUES(?,?,?,?,?,?)",
                    (
                        role,
                        login,
                        login,
                        hashed(self.pin if core_id else self.secret),
                        core_id,
                        login + "@example.invalid",
                    ),
                ).lastrowid
                self.users[login] = {
                    "id": uid,
                    "role": role,
                    "login": login,
                    "label": login,
                    "core_student_id": core_id,
                }
        self.route = {
            "name": "컴퓨터실 사용",
            "keywords": ["컴퓨터실 사용", "Computer Lab"],
            "steps": [self.users[s]["id"] for s in ("teacher", "principal")],
        }
        admin.save_route(self.users["office"], self.route)

    def school(self, same_teacher=False):
        from approval import school_roster

        school_roster.configure(
            {
                "manager": "deputy",
                "principal": "principal",
                "students": {"2601": "2-1", "2602": "2-2"},
                "classes": {
                    "2-1": {
                        "수학": "teacher",
                        "과학": "teacher" if same_teacher else "science",
                    },
                    "2-2": {"수학": "science", "과학": "teacher"},
                },
            }
        )

    def school_pdf(self, activities=None, signature=True, student="2601"):
        from approval import school_intake

        if activities is None:
            activities = [
                ("수학", "Study algebra and graphs"),
                ("과학", "Review lab activities"),
            ]
        return school_intake.fixture_scan(
            self.users[student], activities, signature=signature
        )

    def close(self):
        self.env.stop()
        self.temp.cleanup()

    def pdf(self, number="2601", title="Computer Lab", pages=1):
        with pdf.open() as doc:
            for _ in range(pages):
                pg = doc.new_page()
                pg.insert_text((50, 50), title)
                pg.insert_text((50, 95), "Student ID: " + number)
                pg.insert_text((50, 140), "Student name: " + number)
            return doc.tobytes(no_new_id=True)
