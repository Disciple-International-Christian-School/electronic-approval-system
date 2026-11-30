import hashlib
import json
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path


class Problem(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def require(condition, message, status=400):
    if not condition:
        raise Problem(message, status)


class Store:
    def __init__(self, path, clock=time.time):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.clock = clock
        with self.db() as db:
            db.executescript(Path(__file__).with_name("schema.sql").read_text())

    @contextmanager
    def db(self, write=False):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA secure_delete=ON")
            conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield conn
            conn.commit()
        finally:
            conn.close()

    def person(self, identity):
        with self.db() as db:
            row = db.execute("SELECT * FROM people WHERE id=?", (identity,)).fetchone()
            return dict(row) if row else None

    @staticmethod
    def admin(actor):
        require(actor and actor["role"] == "admin", "관리자 권한이 필요합니다.", 403)

    def add_person(self, actor, identity, role, name, number, email):
        self.admin(actor)
        require(
            role in ("student", "reviewer", "admin") and 0 < len(name.strip()) <= 80,
            "이름과 역할을 확인하세요.",
        )
        require(
            role != "student" or re.fullmatch(r"[0-9]{4}", number or ""),
            "학번 4자리가 필요합니다.",
        )
        require(
            role == "student"
            or re.fullmatch(r"[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]+", email or ""),
            "알림 이메일을 확인하세요.",
        )
        with self.db(True) as db:
            db.execute(
                "INSERT INTO people VALUES (?,?,?,?,?)",
                (
                    identity,
                    role,
                    name.strip(),
                    number if role == "student" else None,
                    email if role != "student" else None,
                ),
            )

    def route(self, actor, label, members):
        self.admin(actor)
        require(
            0 < len(label.strip()) <= 80
            and isinstance(members, list)
            and 0 < len(members) <= 20
            and len(set(members)) == len(members),
            "기안 유형과 중복 없는 결재 순서를 입력하세요.",
        )
        with self.db(True) as db:
            for identity in members:
                require(
                    db.execute(
                        "SELECT 1 FROM people WHERE id=? AND role IN ('admin','reviewer')",
                        (identity,),
                    ).fetchone(),
                    "등록된 교직원을 선택하세요.",
                )
            db.execute(
                "INSERT INTO routes VALUES (?,?) ON CONFLICT(label) DO UPDATE SET reviewers=excluded.reviewers",
                (label.strip(), json.dumps(members)),
            )

    def config(self, actor):
        self.admin(actor)
        with self.db() as db:
            return {
                "people": [
                    dict(r) for r in db.execute("SELECT * FROM people ORDER BY name")
                ],
                "routes": [
                    {"label": r["label"], "members": json.loads(r["reviewers"])}
                    for r in db.execute("SELECT * FROM routes ORDER BY label")
                ],
            }

    @staticmethod
    def row(db, receipt):
        row = db.execute(
            "SELECT receipt,state,owner,route,members,step,version,waiting_since,created,digest FROM cases WHERE receipt=?",
            (receipt,),
        ).fetchone()
        require(row, "기안을 찾을 수 없습니다.", 404)
        return dict(row)

    @staticmethod
    def assigned(row):
        return (
            json.loads(row["members"])[row["step"]]
            if row["state"] == "waiting"
            else None
        )

    def visible(self, row, actor):
        return (
            actor["role"] == "admin"
            or actor["id"] in (row["owner"], self.assigned(row))
            or (
                row["state"] == "approved" and actor["id"] in json.loads(row["members"])
            )
        )

    def detail(self, actor, receipt, file=False):
        with self.db() as db:
            row = self.row(db, receipt)
            require(self.visible(row, actor), "열람 권한이 없습니다.", 403)
            if file:
                return db.execute(
                    "SELECT pdf FROM cases WHERE receipt=?", (receipt,)
                ).fetchone()[0], row["version"]
            row["history"] = [
                dict(r)
                for r in db.execute(
                    "SELECT h.ts,h.version,h.step,p.name actor,a.name assigned,h.action,h.reason,h.digest FROM history h JOIN people p ON p.id=h.actor LEFT JOIN people a ON a.id=h.assigned WHERE receipt=? ORDER BY h.id",
                    (receipt,),
                )
            ]
            row["can_decide"] = actor["id"] == self.assigned(row)
            row["can_edit"] = row["can_decide"] or (
                actor["id"] == row["owner"] and row["state"] in ("changes", "rejected")
            )
            row["reviewer"] = next(
                (
                    p[0]
                    for p in db.execute(
                        "SELECT name FROM people WHERE id=?", (self.assigned(row),)
                    )
                ),
                None,
            )
            row.pop("members")
            return row

    def listing(self, actor=None, query=""):
        with self.db() as db:
            if actor is None:
                return [
                    dict(r)
                    for r in db.execute(
                        "SELECT receipt,state FROM cases ORDER BY created DESC,rowid DESC LIMIT 100"
                    )
                ]
            rows = db.execute(
                "SELECT receipt,state,owner,route,members,step,version,waiting_since,created FROM cases ORDER BY created DESC,rowid DESC"
            )
            return [
                {
                    k: r[k]
                    for k in ("receipt", "state", "route", "version", "waiting_since")
                }
                for r in rows
                if self.visible(r, actor)
                and query.lower() in (r["receipt"] + " " + (r["route"] or "")).lower()
            ]

    def event(self, db, row, actor, action, reason=""):
        db.execute(
            "INSERT INTO history(receipt,ts,version,step,assigned,actor,action,reason,digest) VALUES (?,?,?,?,?,?,?,?,?)",
            (
                row["receipt"],
                int(self.clock()),
                row["version"],
                row["step"],
                self.assigned(row),
                actor["id"],
                action,
                reason,
                row["digest"],
            ),
        )

    def queue(self, db, row, kind):
        db.execute(
            "INSERT OR IGNORE INTO notices(receipt,version,step,kind,recipient) VALUES (?,?,?,?,?)",
            (row["receipt"], row["version"], row["step"], kind, self.assigned(row)),
        )

    def start(self, db, actor, row, number, label):
        owner = db.execute(
            "SELECT id FROM people WHERE role='student' AND student_no=?", (number,)
        ).fetchone()
        route = db.execute(
            "SELECT reviewers FROM routes WHERE label=?", (label,)
        ).fetchone()
        require(owner and route, "등록된 학생과 결재선을 선택하세요.")
        db.execute(
            "UPDATE cases SET state='waiting',owner=?,route=?,members=?,waiting_since=? WHERE receipt=?",
            (owner[0], label, route[0], int(self.clock()), row["receipt"]),
        )
        current = self.row(db, row["receipt"])
        self.event(db, current, actor, "routed")
        self.queue(db, current, "assigned")

    def intake(self, actor, pdf, recognized, attempt=None, source_digest=None):
        self.admin(actor)
        receipt = secrets.token_hex(6).upper()
        with self.db(True) as db:
            if attempt:
                previous = db.execute(
                    "SELECT receipt,source_digest FROM intake_attempts WHERE actor=? AND attempt=?",
                    (actor["id"], attempt),
                ).fetchone()
                if previous:
                    require(
                        previous["source_digest"] == source_digest,
                        "이 접수 요청에는 다른 파일이 연결돼 있습니다.",
                        409,
                    )
                    return previous["receipt"]
            db.execute(
                "INSERT INTO cases(receipt,state,created,digest,pdf) VALUES (?,'submitted',?,?,?)",
                (receipt, int(self.clock()), hashlib.sha256(pdf).hexdigest(), pdf),
            )
            row = self.row(db, receipt)
            if attempt:
                db.execute(
                    "INSERT INTO intake_attempts VALUES (?,?,?,?)",
                    (actor["id"], attempt, source_digest, receipt),
                )
            self.event(db, row, actor, "submitted")

            # Require labeled number, full name and exact document type. Ambiguous scans stay in intake.
            def fields(pattern):
                return set(re.findall(pattern, recognized, re.MULTILINE))

            numbers = fields(r"^\s*(?:학번|Student ID)\s*[:：]\s*([0-9]{4})\s*$")
            names = fields(r"^\s*(?:성명|이름|Name)\s*[:：]\s*([^\r\n]+?)\s*$")
            labels = fields(r"^\s*(?:기안 유형|문서명|Form)\s*[:：]\s*([^\r\n]+?)\s*$")
            if len(numbers) == len(names) == len(labels) == 1:
                number, name, label = numbers.pop(), names.pop(), labels.pop()
                if (
                    db.execute(
                        "SELECT 1 FROM people WHERE student_no=? AND name=?",
                        (number, name),
                    ).fetchone()
                    and db.execute(
                        "SELECT 1 FROM routes WHERE label=?", (label,)
                    ).fetchone()
                ):
                    self.start(db, actor, row, number, label)
        return receipt

    def match(self, actor, receipt, number, label):
        self.admin(actor)
        with self.db(True) as db:
            row = self.row(db, receipt)
            require(row["state"] == "submitted", "접수 상태가 변경되었습니다.", 409)
            self.start(db, actor, row, number, label)

    @staticmethod
    def current(row, version, step):
        require(
            (row["version"], row["step"]) == (version, step),
            "다른 화면에서 처리했습니다. 새로 확인하세요.",
            409,
        )

    def decide(self, actor, receipt, version, step, action, reason):
        require(action in ("approve", "changes", "reject"), "결정 유형을 확인하세요.")
        require(
            isinstance(reason, str)
            and len(reason) <= 2000
            and (action == "approve" or reason.strip()),
            "수정 또는 반려 사유를 입력하세요.",
        )
        with self.db(True) as db:
            row = self.row(db, receipt)
            self.current(row, version, step)
            require(row["state"] == "waiting", "이미 처리된 단계입니다.", 409)
            require(
                self.assigned(row) == actor["id"],
                "현재 결재자만 처리할 수 있습니다.",
                403,
            )
            self.event(db, row, actor, action, reason.strip())
            if action == "approve" and step + 1 < len(json.loads(row["members"])):
                db.execute(
                    "UPDATE cases SET step=step+1,waiting_since=? WHERE receipt=?",
                    (int(self.clock()), receipt),
                )
                self.queue(db, self.row(db, receipt), "assigned")
            else:
                state = {
                    "approve": "approved",
                    "changes": "changes",
                    "reject": "rejected",
                }[action]
                db.execute(
                    "UPDATE cases SET state=?,waiting_since=NULL WHERE receipt=?",
                    (state, receipt),
                )

    def revise(self, actor, receipt, version, step, pdf):
        with self.db(True) as db:
            row = self.row(db, receipt)
            self.current(row, version, step)
            require(
                actor["id"] == self.assigned(row)
                or (
                    row["state"] in ("changes", "rejected")
                    and row["owner"] == actor["id"]
                ),
                "수정 권한이 없습니다.",
                403,
            )
            digest = hashlib.sha256(pdf).hexdigest()
            require(digest != row["digest"], "변경된 문서를 제출하세요.")
            self.event(db, row, actor, "revised_from")
            db.execute(
                "UPDATE cases SET state='waiting', step=0,version=version+1,pdf=?,digest=?,waiting_since=? WHERE receipt=?",
                (pdf, digest, int(self.clock()), receipt),
            )
            current = self.row(db, receipt)
            self.event(db, current, actor, "resubmitted")
            self.queue(db, current, "assigned")
