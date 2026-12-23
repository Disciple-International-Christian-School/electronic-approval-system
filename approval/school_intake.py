"""Register verified paper forms without exposing unverified scans in the lobby."""

from pathlib import Path
import pymupdf as pdf

from . import flow, identity, scan_match, scans, school_form as form, school_roster, subject_paper
from .db import Issue, database, now, record, required


def template(user, layout="numbered"):
    if user["role"] not in ("student", "admin"):
        raise Issue("학생 또는 접수 담당자로 로그인해 주세요.", 403)
    block_layout = subject_paper.LAYOUTS.get(layout)
    if layout != "numbered" and block_layout is None:
        raise Issue("지원하는 종이 기안서 양식을 선택해 주세요.")
    with database() as con:
        config = school_roster.read(con)
    if user["role"] == "student":
        profile = None if identity.demo() else identity.lookup(user["login"])
        if not identity.demo() and (not profile or profile[0] != user.get("core_student_id", profile[0])):
            raise Issue("DICS-Core의 현재 학생 정보를 확인할 수 없습니다.", 403)
        classroom = school_roster.classroom_for(config, user["login"], profile[2] if profile else None)
        if block_layout:
            return subject_paper.render(user["login"], user["label"], layout=block_layout)
        return form.render(config["subjects"], user["login"], user["label"], classroom)
    if block_layout:
        return subject_paper.render(layout=block_layout)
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


def submit(user, nonce, content, filename, token=None, *, allow_queue=False, queued=None, corrections=None, actor=None, manual_review=False):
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
        if allow_queue and queued is None:
            waiting = con.execute("SELECT * FROM school_scan_queue WHERE submitter=? AND nonce=?", (user["id"], nonce)).fetchone()
            if waiting:
                if waiting["digest"] != digest or waiting["title"] != filename:
                    raise Issue("다른 파일에 사용한 접수 식별값입니다. 다시 선택해 주세요.", 409)
                if waiting["status"] == "closed":
                    raise Issue("검토가 종료되었습니다. 다시 스캔해 주세요.", 409)
                return {"verification": public_reason(waiting["reason"]), "queue_id": waiting["id"]}
        config = school_roster.read(con)
    student = user["role"] == "student"
    hint = user["login"] if student else None
    review = [] if allow_queue else None
    changes = (corrections or {}).get("subjects", {})
    body, title, lines, fields = form.read_scan(
        content, filename, config["subjects"], hint, review, changes,
        (corrections or {}).get("signature") is True,
    )
    if any(key not in {f'{line["page"]}:{line["row"]}' for line in lines} for key in changes):
        raise Issue("원본에 있는 활동 줄만 보정할 수 있습니다.")
    choice = (corrections or {}).get("student")
    try:
        match = scan_match.resolve(user, fields, allow_queue, choice["number"] if choice else None)
    except Issue as exc:
        if exc.status != 503 or not allow_queue:
            raise
        if corrections:
            raise Issue("DICS-Core 연결이 복구된 뒤 다시 확인해 주세요.", 503)
        return defer(user, nonce, filename, digest, content, "core", queued, manual_review)
    check_session()
    if match.correction or choice:
        if corrections is None:
            return defer(user, nonce, filename, digest, content, "identity", queued)
        if not queued or not actor or actor["role"] != "admin":
            raise Issue("관리자 권한이 필요합니다.", 403)
        match.confirm(queued, choice)
    number, profile = match.number, match.profile
    if review or (manual_review and not corrections):
        if corrections:
            raise Issue("불확실한 서명과 활동별 과목을 모두 확인해 주세요.")
        return defer(user, nonce, filename, digest, content, "review", queued)
    with database(True) as con:
        old = _existing(con, user, nonce, title, digest)
        if old:
            return old
        if queued and not con.execute("SELECT 1 FROM school_scan_queue WHERE id=? AND status='waiting'", (queued,)).fetchone():
            raise Issue("이미 처리된 스캔입니다.", 409)
        current = school_roster.read(con)
        if current["subjects"] != config["subjects"]:
            raise Issue("과목 양식이 변경되었습니다. 새 양식을 확인해 주세요.", 409)
        classroom = school_roster.classroom_for(current, number, profile[2] if len(profile) > 2 else None)
        teachers = current["classes"][classroom]
        if any(row["subject"] not in teachers for row in lines):
            raise Issue("학급의 과목 배정과 표시가 일치하지 않습니다. 종이와 배정표를 확인해 주세요.")
        owner = identity.remember(con, number, *profile[:2])
        reused = con.execute(
            """SELECT 1 FROM docs d
             JOIN school_scan_receipts r ON r.doc=d.id JOIN versions v ON v.doc=d.id AND v.rev=1
             WHERE d.owner=? AND (r.input_hash=? OR v.sha256=?)
               AND (d.status='rejected' OR EXISTS (
                   SELECT 1 FROM approval_tasks t WHERE t.doc=d.id AND t.kind='subject' AND t.state='rejected'
               )) LIMIT 1""",
            (owner, digest, scans.fingerprint(body))
        ).fetchone()
        if reused:
            raise Issue("거절된 원본입니다. 새 기안서를 작성하고 학생리더 서명을 다시 받아 주세요.")
        doc = subjects.create(
            con, user, nonce, owner, body, title, lines, teachers, current["manager"],
            current["principal"]
        )
        con.execute("INSERT INTO school_scan_receipts VALUES(?,?)", (doc["id"], digest))
        con.execute("INSERT INTO scan_originals VALUES(?,?)", (doc["id"], content))
        con.execute("INSERT INTO school_status(doc,classroom,grade,section) VALUES(?,?,?,?)",
                    (doc["id"], classroom, profile[3] if len(profile)>3 else None,
                     profile[4] if len(profile)>4 else None))
        if queued:
            con.execute("UPDATE school_scan_queue SET status='registered',doc=?,raw=X'' WHERE id=?", (doc["id"], queued))
        if actor:
            flow.log(con, doc, "scan_correct", actor["id"])
            record(con, actor["id"], "scan_correct", {"doc": doc["id"], "subjects": changes,
                                                      "signature_confirmed": corrections.get("signature") is True,
                                                      "identity_field": match.correction})
        return doc


def public_reason(reason):
    return "review" if reason == "identity" else reason


def defer(user, nonce, filename, digest, content, reason, queued, manual_review=False):
    t = now()
    with database(True) as con:
        if queued:
            con.execute("UPDATE school_scan_queue SET reason=?,next_attempt=? WHERE id=? AND status='waiting'",
                        (reason, t + 60, queued))
        else:
            con.execute("""INSERT OR IGNORE INTO school_scan_queue(submitter,nonce,title,digest,raw,reason,created,next_attempt,manual_review)
                VALUES(?,?,?,?,?,?,?,?,?)""", (user["id"], nonce, filename, digest, content, reason, t, t + 60, manual_review))
            row = con.execute("SELECT id,digest,title,reason FROM school_scan_queue WHERE submitter=? AND nonce=?",
                              (user["id"], nonce)).fetchone()
            if row["digest"] != digest or row["title"] != filename:
                raise Issue("다른 파일에 사용한 접수 식별값입니다.", 409)
            queued, reason = row["id"], row["reason"]
    return {"verification": public_reason(reason), "queue_id": queued}


def queue_entry(queue_id):
    with database() as con:
        row = con.execute("""SELECT q.*,u.id user_id,u.role,u.login,u.label,u.core_student_id FROM school_scan_queue q
             JOIN users u ON u.id=q.submitter WHERE q.id=? AND q.status='waiting'""", (queue_id,)).fetchone()
        if not row:
            raise Issue("검토 대기 중인 스캔을 찾을 수 없습니다.", 404)
        config = school_roster.read(con)
    return dict(row), config


def queued_user(row):
    return {**row, "id": row["user_id"]}


def retry_due(t=None):
    t = now() if t is None else t
    with database(True) as con:
        queued = [r[0] for r in con.execute("""SELECT id FROM school_scan_queue
            WHERE status='waiting' AND reason='core' AND next_attempt<=? ORDER BY id LIMIT 4""", (t,))]
        con.executemany("UPDATE school_scan_queue SET next_attempt=? WHERE id=?", [(t + 90, q) for q in queued])
    for key in queued:
        try:
            row, _ = queue_entry(key)
            submit(queued_user(row), row["nonce"], row["raw"], row["title"],
                   allow_queue=True, queued=key, manual_review=bool(row["manual_review"]))
        except Issue as exc:
            if exc.status in (400,403,409):
                with database(True) as con:
                    con.execute("UPDATE school_scan_queue SET reason='rescan' WHERE id=? AND status='waiting'", (key,))


def review_info(user, key):
    if user["role"] != "admin":
        raise Issue("관리자 권한이 필요합니다.", 403)
    row, config = queue_entry(key)
    if row["reason"] not in ("review", "identity"):
        raise Issue("인식 보정 대기 상태가 아닙니다.", 409)
    review = []
    body, _, lines, fields = form.read_scan(row["raw"], row["title"], config["subjects"],
                                     row["login"] if row["role"] == "student" else None, review)
    with pdf.open(stream=body, filetype="pdf") as doc:
        pages = len(doc)
    result = {"title": row["title"], "pages": pages, "lines": lines, "review": review}
    if row["reason"] == "identity":
        match = scan_match.resolve(queued_user(row), fields, True)
        if not match.correction:
            raise Issue("학생 정보가 달라졌습니다. 다시 스캔해 주세요.", 409)
        result["identity"] = match.suggestions(key, fields[0][0])
    return result


def review_page(user, key, page):
    if user["role"] != "admin":
        raise Issue("관리자 권한이 필요합니다.", 403)
    row, config = queue_entry(key)
    body, *_ = form.read_scan(row["raw"], row["title"], config["subjects"],
                              row["login"] if row["role"] == "student" else None, [])
    return scans.page_image(body, page)


def review_scan(user, key, data):
    if user["role"] != "admin":
        raise Issue("관리자 권한이 필요합니다.", 403)
    if data.get("op") == "rescan":
        with database(True) as con:
            if not con.execute("""UPDATE school_scan_queue SET status='closed',raw=X''
                WHERE id=? AND status='waiting'""", (key,)).rowcount:
                raise Issue("검토 대기 중인 스캔을 찾을 수 없습니다.", 404)
            record(con, user["id"], "scan_rescan", {"queue_id": key})
        return {"ok": True}
    choices = data.get("subjects", {})
    if not isinstance(choices, dict) or len(choices) > 96 or any(not isinstance(v, str) for v in choices.values()):
        raise Issue("보정할 과목을 확인해 주세요.")
    row, config = queue_entry(key)
    if row["reason"] not in ("review", "identity"):
        raise Issue("인식 보정 대기 상태가 아닙니다.", 409)
    choice = data.get("student")
    if data.get("op") == "find_student":
        if row["reason"] != "identity" or row["role"] != "admin":
            raise Issue("학번 검색 대상이 아닙니다.")
        number = identity.student_number(data.get("number"))
        _, _, _, fields = form.read_scan(row["raw"], row["title"], config["subjects"], None, [])
        match = scan_match.resolve(queued_user(row), fields, True, number)
        if match.correction != "number":
            raise Issue("원본 학번을 변경할 수 없습니다.")
        return scan_match.candidate(key, number, match.profile)
    if row["reason"] == "identity":
        if not isinstance(choice, dict) or not isinstance(choice.get("number"), str):
            raise Issue("원본과 일치하는 학생을 선택해 주세요.")
    elif choice is not None:
        raise Issue("학생 보정 대상이 아닙니다.")
    return submit(queued_user(row), row["nonce"], row["raw"], row["title"],
                  allow_queue=True, queued=key, corrections={"subjects": choices, "signature": data.get("signature"), "student": choice},
                  actor=user)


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
            x, y = form.SIGNATURE[:2]
            points = [(x + dx, y + dy) for dx, dy in
                      ((16, 25), (20, 9), (24, 27), (31, 14), (29, 24), (41, 18), (51, 21))]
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
