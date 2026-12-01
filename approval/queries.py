import os

import pymupdf as pdf

from . import flow, school_reads, subjects
from .db import Issue, database, now, rows

LABELS = {
    "submit": "제출 완료",
    "routed": "결재선 확정",
    "approve": "승인",
    "revise": "수정 요청",
    "reject": "반려",
    "resubmit": "수정본 재제출",
}


def list_docs(user, search, status, page):
    filters = ["1=1"]
    params = []
    if user["role"] == "student":
        filters.append("d.owner=?")
        params.append(user["id"])
    if user["role"] == "staff":
        filters.append(
            """((d.status='pending' AND (s.uid=? OR (? AND EXISTS (SELECT 1 FROM delegates g WHERE
            g.principal=s.uid AND g.deputy=? AND g.starts<=? AND g.ends>? AND g.revoked IS NULL))))
            OR (d.status='approved' AND EXISTS (SELECT 1 FROM events e WHERE e.doc=d.id AND e.action='approve' AND e.actor=?))
            OR EXISTS (SELECT 1 FROM approval_tasks t WHERE t.doc=d.id AND t.uid=?
                       AND t.state IN ('pending','approved','rejected')))"""
        )
        params += [
            user["id"],
            os.getenv("DICS_DELEGATION") == "1",
            user["id"],
            now(),
            now(),
            user["id"],
            user["id"],
        ]
    if status == "overdue":
        filters.append("d.status='pending' AND d.since<=?")
        params.append(now() - 7200)
    elif status:
        filters.append("d.status=?")
        params.append(status)
    if search:
        filters.append(
            "(instr(lower(d.code),lower(?))>0 OR instr(lower(d.title),lower(?))>0)"
        )
        params += [search, search]
    base = (
        " FROM docs d LEFT JOIN steps s ON s.doc=d.id AND s.seq=d.step LEFT JOIN users u ON u.id=s.uid WHERE "
        + " AND ".join(filters)
    )
    with database() as con:
        count = con.execute("SELECT count(*)" + base, params).fetchone()[0]
        items = rows(
            con,
            "SELECT d.id,d.code,d.title,d.status,d.rev,d.updated,d.step,d.since,u.label handler"
            + base
            + " ORDER BY d.updated DESC,d.id DESC LIMIT 30 OFFSET ?",
            [*params, page * 30],
        )
        school_reads.add_summaries(con, items)
        return {"items": items, "total": count}


def board(search, status, page):
    with database() as con:
        # Older resolved cases disappear from the shared screen, but remain in the personal archive.
        base = " FROM docs WHERE (status NOT IN ('approved','rejected') OR updated>=?)"
        args = [now() - 7 * 86400]
        counts = {
            r[0]: r[1]
            for r in con.execute(
                "SELECT status,count(*)" + base + " GROUP BY status", args
            )
        }
        if search:
            base += " AND instr(code,upper(?))>0"
            args.append(search)
        if status:
            base += " AND status=?"
            args.append(status)
        items = rows(
            con,
            "SELECT id,code,status,step"
            + base
            + " ORDER BY updated DESC,id DESC LIMIT 12 OFFSET ?",
            [*args, page * 12],
        )
        school_reads.add_summaries(con, items)
        for item in items:
            del item["id"], item["step"]
        return {
            "items": items,
            "total": con.execute("SELECT count(*)" + base, args).fetchone()[0],
            "counts": counts,
            "asof": now(),
        }


def detail(user, doc_id):
    with database() as con:
        d = flow.get(con, doc_id)
        if flow.is_school(con, doc_id):
            school_reads.access(con, d, user)
            d["school"] = school_reads.private_projection(con, d, user)
            d["can_decide"] = bool(d["school"]["tasks"])
            d["can_revise"] = False
            d["steps"] = []
            d["events"] = school_reads.decision_events(con, d, user)
        else:
            flow.access(con, d, user)
            d["can_decide"] = bool(flow.actor_for(con, d, user))
            d["can_revise"] = d["owner"] == user["id"] and d["status"] in (
                "revision",
                "rejected",
            )
            d["steps"] = rows(
                con,
                "SELECT s.seq,u.label FROM steps s JOIN users u ON u.id=s.uid WHERE s.doc=? ORDER BY s.seq",
                (doc_id,),
            )
            d["events"] = rows(
                con,
                """SELECT e.rev,e.step,e.action,actor.label actor,p.label principal,e.delegation,e.reason,e.at
                FROM events e JOIN users actor ON actor.id=e.actor LEFT JOIN users p ON p.id=e.principal
                WHERE e.doc=? ORDER BY e.id DESC""",
                (doc_id,),
            )
        d["versions"] = rows(
            con,
            "SELECT rev,sha256,at,method FROM versions WHERE doc=? ORDER BY rev DESC",
            (doc_id,),
        )
        if user["role"] == "admin":
            owner = con.execute(
                "SELECT login FROM users WHERE id=?", (d["owner"],)
            ).fetchone()
            d["student"] = owner[0] if owner else ""
        else:
            d.pop("hinted_login")
            d.pop("review")
        d.pop("owner")
        with pdf.open(
            stream=con.execute(
                "SELECT file FROM docs WHERE id=?", (doc_id,)
            ).fetchone()[0],
            filetype="pdf",
        ) as src:
            d["pages"] = len(src)
        return d


def file_data(user, doc_id, stamp=None, final=False, editing=False):
    with database() as con:
        d = flow.get(con, doc_id)
        school = flow.is_school(con, doc_id)
        if school:
            school_reads.access(con, d, user)
            if editing:
                raise Issue("이 기안서를 다시 신청하려면 새로 서명받아 접수해 주세요.", 403)
        else:
            flow.access(con, d, user)
        if stamp is not None:
            flow.check_stamp(d, {"stamp": stamp})
        if final and user["role"] == "student":
            raise Issue("공용 학생 화면에서는 미리보기를 이용해 주세요.", 403)
        if final and d["status"] != "approved":
            raise Issue("최종 승인 후 내려받을 수 있습니다.", 403)
        if editing and (
            d["owner"] != user["id"] or d["status"] not in ("revision", "rejected")
        ):
            raise Issue("본인 문서의 수정 가능 상태를 확인해 주세요.", 403)
        body = con.execute("SELECT file FROM docs WHERE id=?", (doc_id,)).fetchone()[0]
        if school:
            lines = rows(con, "SELECT id,page FROM approval_lines WHERE doc=?", (doc_id,))
            marks = subjects.committed_marks(con, doc_id)
    if school:
        body = school_reads.render_marks(body, lines, marks)
    return body, d


def final_file(user, doc_id):
    body, d = file_data(user, doc_id, final=True)
    info = detail(user, doc_id)
    with pdf.open(stream=body, filetype="pdf") as result:
        page = None
        y = 0

        def line(text, size=11):
            nonlocal y, page
            if page is None or y > 785:
                page = result.new_page(width=595, height=842)
                y = 50
            # Wrap even long unbroken Korean names and approval reasons.
            chunk = ""
            for char in text.replace("\n", " "):
                if (
                    pdf.get_text_length(chunk + char, fontname="korea", fontsize=size)
                    > 500
                ):
                    line(chunk, size)
                    chunk = ""
                chunk += char
            if page is None or y > 785:
                page = result.new_page(width=595, height=842)
                y = 50
            page.insert_text((42, y), chunk, fontname="korea", fontsize=size)
            y += size + 8

        from datetime import datetime, timezone, timedelta

        kst = timezone(timedelta(hours=9))
        line("DICS  최종 승인 기록", 19)
        line(info["title"], 14)
        line(f'접수번호 {d["code"]}  |  최종 개정 {d["rev"]}')
        label = "접수 원본 SHA-256 " if "school" in info else "최종 스캔 SHA-256 "
        line(label + info["versions"][0]["sha256"], 8)
        if "school" in info:
            usage = {
                "allowed": "사용 가능",
                "partial": "취소선 제외 사용 가능",
                "denied": "최종 사용 불가",
            }
            for subject in info["school"]["subjects"]:
                line(f'{subject["name"]} · {usage[subject["use"]]}')

        for event in reversed(info["events"]):
            date = datetime.fromtimestamp(event["at"], kst).strftime("%Y-%m-%d %H:%M")
            context = event.get("subject") or {
                "manager": "담당 선생님", "principal": "교장 선생님"
            }.get(event.get("kind"), "")
            action_label = event.get("label") or LABELS[event["action"]]
            line(
                f'{context + " · " if context else ""}{date} KST  ·  v{event["rev"]}  ·  '
                f'{event["step"]}단계  ·  {action_label}  ·  {event["actor"]}'
            )
            if event["delegation"]:
                line("대리 승인 · 원 담당자 " + event["principal"])
            if event["reason"]:
                line(event["reason"])
        return result.tobytes(garbage=4, deflate=True), d["code"]
