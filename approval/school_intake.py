"""Register verified paper forms without exposing unverified scans in the lobby."""

from pathlib import Path
import pymupdf as pdf

from . import flow, identity, scans, school_form as form, school_roster
from .db import Issue, database, required


def template(user):
    if user["role"] not in ("student", "admin"):
        raise Issue("학생 또는 접수 담당자로 로그인해 주세요.", 403)
    with database() as con:
        config = school_roster.read(con)
    if user["role"] == "student":
        school_roster.teachers(config, user["login"])
        return form.render(config["subjects"], user["login"], user["label"])
    return form.render(config["subjects"])


def _existing(con, user, nonce, title, digest):
    row = con.execute(
        """SELECT d.id,d.title,s.input_hash FROM docs d
            LEFT JOIN school_scan_receipts s ON s.doc=d.id WHERE d.submitter=? AND d.nonce=?""",
        (user["id"], nonce)
    ).fetchone()
    if not row:
        return None
    if row["input_hash"] != digest or row["title"] != title:
        raise Issue("다른 파일에 사용한 접수 식별값입니다. 다시 선택해 주세요.", 409)
    return flow.get(con, row["id"])


def submit(user, nonce, content, filename, token=None):
    from . import subjects
    if user["role"] not in ("student", "admin"):
        raise Issue("기안서 등록 권한이 없습니다.", 403)
    nonce = required(nonce, "접수 식별값", 100)
    filename = required(filename, "파일명", 200)
    title = Path(filename.replace("\\", "/")).stem[:160]
    digest = scans.fingerprint(content)

    def check_session():
        if token is not None and identity.session(token)["id"] != user["id"]:
            raise Issue("다시 로그인해 주세요.", 401)

    check_session()
    with database() as con:
        old = _existing(con, user, nonce, title, digest)
        if old:
            return old
        config = school_roster.read(con)
    student = user["role"] == "student"
    hint = user["login"] if student else None
    body, title, lines, fields = form.read_scan(content, filename, config["subjects"], hint)
    number = fields[0][0]
    if (student and number != hint) or any(n != number for n, _ in fields):
        raise Issue("기안서와 학생의 학번을 확인하고 종이를 다시 스캔해 주세요.")
    # An authenticated student's identity was already resolved by CORE at sign-in.
    # A filing administrator must resolve the number through the school's roster.
    profile = (user["core_student_id"], user["label"]) if student else identity.lookup(number)
    if not profile or not profile[0]:
        raise Issue("학교 명단에서 학번을 확인할 수 없습니다. 종이를 확인하고 다시 스캔해 주세요.")
    for _, region in fields:
        form.check_name(region, profile[1])
    check_session()
    with database(True) as con:
        old = _existing(con, user, nonce, title, digest)
        if old:
            return old
        current = school_roster.read(con)
        if current["subjects"] != config["subjects"]:
            raise Issue("과목 양식이 변경되었습니다. 새 양식을 확인해 주세요.", 409)
        teachers = school_roster.teachers(current, number)
        if any(row["subject"] not in teachers for row in lines):
            raise Issue("학급의 과목 배정과 표시가 일치하지 않습니다. 종이와 배정표를 확인해 주세요.")
        owner = user["id"] if student else identity.remember(con, number, *profile)
        reused = con.execute(
            """SELECT 1 FROM docs d
             JOIN school_scan_receipts r ON r.doc=d.id JOIN versions v ON v.doc=d.id AND v.rev=1
             WHERE d.owner=? AND d.status='rejected' AND (r.input_hash=? OR v.sha256=?) LIMIT 1""",
            (owner, digest, scans.fingerprint(body))
        ).fetchone()
        if reused:
            raise Issue("거절된 원본입니다. 새 기안서를 작성하고 학생리더 서명을 다시 받아 주세요.")
        doc = subjects.create(
            con, user, nonce, owner, body, title, lines, teachers, current["manager"],
            current["principal"]
        )
        con.execute("INSERT INTO school_scan_receipts VALUES(?,?)", (doc["id"], digest))
        return doc


def fixture_scan(user, activities=None, signature=True):
    """Create a filled fictional scan in demo mode; use real signatures at school."""
    if not identity.demo():
        raise Issue("예시는 데모 모드에서만 만들 수 있습니다.")
    if user["role"] != "student":
        raise Issue("예시 스캔에는 데모 학생이 필요합니다.")
    with database() as con:
        config = school_roster.read(con)
        names = list(school_roster.teachers(config, user["login"]))
    if activities is None:
        activities = [(s, "Sample computer activity") for s in names[:3]]
    grouped = form.groups(config["subjects"])
    with pdf.open(stream=template(user), filetype="pdf") as doc:
        if signature:
            points = [
                (366, 164), (370, 148), (374, 166), (381, 153), (379, 163), (391, 157), (401, 160)
            ]
            doc[0].draw_polyline(points, color=(.08, .11, .17), width=1.6)
        for page_no, labels in enumerate(grouped):
            rows = [(s, t) for s, t in activities if s in labels]
            if len(rows) > form.ROWS:
                raise Issue("예시 활동이 한 쪽 줄 수를 초과했습니다.")
            page = doc[page_no]
            for i, (subject, line) in enumerate(rows):
                y = form.TOP + form.PITCH * (i + .5)
                form.text(page, form.CONTENT_X[0] + 4, y + 4, line, 12)
                page.draw_circle(
                    (form.SUBJECT_X + form.SPACING * labels.index(subject), y), 5.4, fill=(0, 0, 0),
                    color=(0, 0, 0)
                )
        return doc.tobytes(garbage=4, deflate=True, no_new_id=True)
