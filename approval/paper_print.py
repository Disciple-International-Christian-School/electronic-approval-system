"""Per-page paper copies of committed school decisions, without changing the scan."""

import base64
from datetime import datetime

import pymupdf as pdf

from . import flow, school_admin, school_form, school_reads, subject_paper, subjects
from .db import Issue, database, now, rows

LEFT, RIGHT = 59.6, 535.8
DARK, APPROVED, RED = (.12, .16, .19), (.02, .27, .35), (.55, .10, .08)


def label(page, x0, x1, y, value, size=9, color=DARK, center=True):
    value = " ".join(value.split())
    if not value:
        return
    face = school_form.font_for(value)
    length = pdf.get_text_length(value, fontname=face, fontsize=1)
    size = min(size, (x1-x0-4) / max(1, length))
    x = (x0+x1-length*size)/2 if center else x0
    page.insert_text((x, y), value, fontname=face, fontsize=size, color=color)


def grid(page, cells, tasks=None, top=687):
    """A cell keeps its physical block index even when earlier blocks are blank."""
    width = (RIGHT-LEFT)/len(cells)
    bottom = top + 60
    page.draw_rect((LEFT, top, RIGHT, top+17), color=None, fill=(.94,.95,.95))
    page.draw_rect((LEFT, top, RIGHT, bottom), color=DARK, width=.65)
    page.draw_line((LEFT, top+17), (RIGHT, top+17), color=DARK, width=.45)
    for i, subject in enumerate(cells):
        left, right = LEFT+i*width, LEFT+(i+1)*width
        if i:
            page.draw_line((left, top), (left, bottom), color=DARK, width=.45)
        if tasks is None:
            label(page, left, right, top+12, f"{i+1}번 과목 교사")
            continue
        if not subject:
            label(page, left, right, top+12, f"{i+1}번  미신청", color=(.40,.43,.44))
            page.draw_line((left+4,bottom-3),(right-4,top+20), color=(.75,)*3, width=.5)
            continue
        t = tasks[subject]
        signed = t["state"] == "approved" and t["action"] == "approve"
        state = "승인" if signed else "거절" if t["state"] == "rejected" else "대기"
        color = APPROVED if signed else RED if state == "거절" else DARK
        label(page, left+2, right-2, top+12, f"{i+1}번 {subject} · 온라인 {state}", 8.5, color)
        if not signed:
            continue
        if t["ink"]:
            page.insert_image((left+8, top+19, right-8, bottom-13), stream=t["ink"])
        else:
            label(page, left, right, top+36, "전자 승인", 10, APPROVED)
        date = datetime.fromtimestamp(t["finished"], school_admin.SEOUL).strftime("%Y.%m.%d")
        label(page, left+2, right-2, bottom-4, t["signer"] + "  " + date, 8, APPROVED)


def blank_footer(page, slots):
    label(page, LEFT, RIGHT, 681, "과목 교사 결재", 10, center=False)
    grid(page, [None]*slots)
    for i, line in enumerate((
        "신청할 칸만 작성하고 나머지는 비워 두세요. 사용 희망일 하루 전까지 학생리더 서명을 받아 제출합니다.",
        "각 과목 선생님은 해당 번호의 칸에 결재합니다. 온라인 거절 과목의 전산 재신청은 새 기안서로 합니다.",
        "담당 선생님과 교장 선생님의 최종 승인을 받은 활동과 사이트만 최종 승인 시각부터 7일간 사용할 수 있습니다.",
    )):
        label(page, LEFT, RIGHT, 763+i*12, line, 8.1, center=False)


def page_cells(page, blocks, lines):
    if blocks:
        cells = [None]*blocks[0]["slots"]
        for item in blocks:
            cells[item["slot"]] = item["subject"]
        return cells, True
    # Pre-migration scans have normalized coordinates but no saved block index.
    if abs(page.rect.width/page.rect.height - school_form.W/school_form.H) < .02:
        gray = subject_paper.lit_gray(school_form.page_image(page))
        for layout in subject_paper.LAYOUTS.values():
            if subject_paper.matches_print(gray, layout):
                cells = [None]*layout.slots
                for line in lines:
                    y = (line["y0"]+line["y1"])*school_form.H/2
                    slot = int((y-subject_paper.TABLE_TOP)//layout.pitch)
                    if not 0 <= slot < len(cells) or cells[slot] not in (None, line["subject"]):
                        break
                    cells[slot] = line["subject"]
                else:
                    return cells, True
    # Keep all of a numbered / older scan. Use subject order instead of guessing slots.
    return list(dict.fromkeys(line["subject"] for line in lines)), False


def compose(body, doc, blocks, lines, tasks, images):
    pages = []
    state = {"pending":"결재 진행 중", "rejected":"온라인 반려", "approved":"최종 승인"}[doc["status"]]
    if doc.get("reapproval"):
        state = "재결재 중"
    when = datetime.fromtimestamp(now(), school_admin.SEOUL).strftime("%Y.%m.%d %H:%M")
    with pdf.open(stream=body, filetype="pdf") as src, pdf.open() as out:
        for index, original in enumerate(src):
            cells, fixed = page_cells(original, [b for b in blocks if b["page"] == index],
                                      [line for line in lines if line["page"] == index])
            # A numbered sheet has at most eight subject options.
            groups = [cells[i:i+4] for i in range(0, len(cells), 4)]
            offset = max(0, len(groups)-1)*65
            with pdf.open() as sheet:
                p = sheet.new_page(width=595, height=842)
                if fixed:
                    # Rebuild the whole signature area from decisions, never from scanned ink.
                    area = pdf.Rect(0, 0, 595, 667)
                    p.show_pdf_page(area, src, index, clip=area)
                else:
                    p.show_pdf_page(pdf.Rect(0, 6, 595, 661-offset), src, index)
                label(p, LEFT, 290, 681-offset, "과목 교사 결재   /   " + state, 10, center=False)
                label(p, 301, RIGHT, 681-offset, f'{doc["code"]}   |   {when} KST   |   {index+1}/{len(src)}', 9)
                for j, group in enumerate(groups):
                    grid(p, group, tasks, 687-offset+65*j)
                note = ("최종 승인본  ·  취소선과 거절된 과목은 사용 대상에서 제외됩니다."
                        if doc["status"] == "approved" else "대면 결재용  ·  사용 허가서가 아닙니다.")
                label(p, LEFT, RIGHT, 766, note, 10, APPROVED if doc["status"] == "approved" else RED)
                label(p, LEFT, RIGHT, 782, "종이 서명은 온라인 결재 상태를 바꾸지 않습니다. 사용 전 최종 승인과 기한을 확인하세요.", 8.6)
                label(p, LEFT, RIGHT, 798, doc["stage_summary"], 8.5)
                if doc.get("expires_at"):
                    expiry = datetime.fromtimestamp(doc["expires_at"], school_admin.SEOUL).strftime("%Y.%m.%d %H:%M")
                    label(p, LEFT, RIGHT, 814, "사용 기한  " + expiry + " (한국 시간)", 9)
                # Flatten to a single page image. Do not distribute reusable signature objects.
                pix = p.get_pixmap(matrix=pdf.Matrix(3,3), alpha=False)
                jpg = pix.tobytes("jpeg", jpg_quality=93)
                if images:
                    pages.append(base64.b64encode(jpg).decode("ascii"))
                else:
                    dest = out.new_page(width=595, height=842)
                    dest.insert_image(dest.rect, stream=jpg)
        return pages if images else out.tobytes(garbage=4, deflate=True)


def paper_file(user, doc_id, images=False):
    from .queries import lifecycle
    with database() as con:
        doc = lifecycle(con, flow.get(con, doc_id), user)
        if not flow.is_school(con, doc_id):
            raise Issue("과목별 기안서를 선택해 주세요.", 404)
        school_reads.access(con, doc, user)
        if doc["status"] not in ("pending", "approved", "rejected"):
            raise Issue("회수·만료된 기안서는 대면 결재용으로 출력할 수 없습니다.", 403)
        body = con.execute("SELECT file FROM docs WHERE id=?", (doc_id,)).fetchone()[0]
        blocks = rows(con, "SELECT * FROM paper_blocks WHERE doc=? ORDER BY page,slot", (doc_id,))
        lines = rows(con, "SELECT * FROM approval_lines WHERE doc=? ORDER BY id", (doc_id,))
        marks = subjects.committed_marks(con, doc_id)
        stages = rows(con, """SELECT t.kind,t.state,u.label,t.finished FROM approval_tasks t
                           JOIN users u ON u.id=t.uid WHERE t.doc=? AND t.kind!='subject' ORDER BY t.id""", (doc_id,))
        summary = []
        for stage in stages:
            title = "담당" if stage["kind"] == "manager" else "교장"
            status = {"blocked":"미진행","pending":"대기","approved":"승인","rejected":"거절"}[stage["state"]]
            if stage["finished"]:
                date = datetime.fromtimestamp(stage["finished"], school_admin.SEOUL).strftime("%m.%d")
                status += " " + stage["label"] + " " + date
            summary.append(title + " " + status)
        doc["stage_summary"] = "  /  ".join(summary)
        decisions = rows(con, """SELECT t.subject,t.state,t.finished,e.action,
                                  coalesce(s.signer,u.label) signer,s.ink
            FROM approval_tasks t JOIN users u ON u.id=t.uid
            LEFT JOIN events e ON e.id=t.event_id AND e.doc=t.doc AND e.actor=t.uid
            LEFT JOIN subject_signatures s ON s.event_id=e.id
            WHERE t.doc=? AND t.kind='subject'""", (doc_id,))
    marked = school_reads.render_marks(body, lines, marks)
    result = compose(marked, doc, blocks, lines, {t["subject"]: t for t in decisions}, images)
    with database() as con:
        current = lifecycle(con, flow.get(con, doc_id), user)
        school_reads.access(con, current, user)
        if (current["stamp"], current["status"]) != (doc["stamp"], doc["status"]):
            raise Issue("결재 상태가 바뀌었습니다. 다시 출력해 주세요.", 409)
    return result, doc
