"""School-owned class lists and subject assignments, snapshotted on submission."""

import json

from .db import Issue, database, required
from .identity import student_number


def initialize(con):
    con.execute(
        "CREATE TABLE IF NOT EXISTS school_directory (id INTEGER PRIMARY KEY CHECK(id=1), config TEXT NOT NULL)"
    )
    con.execute(
        """CREATE TABLE IF NOT EXISTS school_scan_receipts
                (doc INTEGER PRIMARY KEY REFERENCES docs, input_hash TEXT NOT NULL)"""
    )


def _label(value, key, limit=100):
    value = required(value, key, limit)
    if any(ord(c) < 32 for c in value):
        raise Issue(f"{key}에 줄바꿈을 사용할 수 없습니다.")
    return value


def configure(config):
    if not isinstance(config, dict):
        raise Issue("학교 배정표 형식을 확인해 주세요.")
    class_input = config.get("classes")
    students = config.get("students")
    if not isinstance(class_input,
                      dict) or not class_input or not isinstance(students, dict) or not students:
        raise Issue("학생별 학급과 학급별 과목 배정을 입력해 주세요.")
    with database(True) as con:
        staff = {
            r["login"]: r["id"]
            for r in con.execute("SELECT login,id FROM users WHERE role='staff'")
        }

        def teacher(login):
            login = _label(login, "교직원 계정", 254)
            if login not in staff:
                raise Issue(f"등록된 교직원 계정이 아닙니다: {login}")
            return staff[login]

        classes = {}
        for classroom, subjects in class_input.items():
            if not isinstance(subjects, dict) or not subjects:
                raise Issue("각 학급에 한 과목 이상을 배정해 주세요.")
            key = _label(classroom, "학급")
            if key in classes:
                raise Issue("학급명이 중복되었습니다.")
            entries = {}
            for name, login in subjects.items():
                name = _label(name, "과목명", 12)
                if name in entries:
                    raise Issue("같은 학급의 과목명이 중복되었습니다.")
                entries[name] = teacher(login)
            classes[key] = entries
        roster = {}
        for number, classroom in students.items():
            if not isinstance(classroom, str) or classroom not in classes:
                raise Issue("학생의 학급과 과목 배정표를 대조해 주세요.")
            roster[student_number(number)] = classroom
        subjects = list(dict.fromkeys(name for entries in classes.values() for name in entries))
        if len(subjects) > 96:
            raise Issue("한 양식은 최대 96과목까지 지원합니다.")
        saved = {
            "manager": teacher(config.get("manager")),
            "principal": teacher(config.get("principal")),
            "students": roster,
            "classes": classes,
            "subjects": subjects
        }
        con.execute(
            "INSERT OR REPLACE INTO school_directory VALUES(1,?)",
            (json.dumps(saved, ensure_ascii=False), )
        )


def read(con):
    row = con.execute("SELECT config FROM school_directory WHERE id=1").fetchone()
    if not row:
        raise Issue("학교 학급·과목별 결재자 배정표를 먼저 설정해 주세요.", 503)
    return json.loads(row[0])


def teachers(config, number):
    classroom = config["students"].get(number)
    if classroom is None:
        raise Issue("학교 명단에 학생의 학급 배정이 없습니다. 담당자에게 확인해 주세요.")
    return config["classes"][classroom]
