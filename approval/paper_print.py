"""Per-page paper copies of committed school decisions, without changing the scan."""

import base64
import re
from datetime import datetime

import pymupdf as pdf

from . import flow, school_admin, school_form, school_reads, subject_paper, subjects
from .db import Issue, database, now, rows

LEFT, RIGHT = 59.6, 535.8
DARK, APPROVED, RED = (.12, .16, .19), (.02, .27, .35), (.55, .10, .08)


def text_runs(value):
    # The built-in Korean PDF font gives Latin letters and dates full-width cells.
    for word in re.findall(r"[ -~]+|[^ -~]+", " ".join(value.split())):
        face = school_form.font_for(word)
        yield word, face, pdf.get_text_length(word, fontname=face, fontsize=1)


def label(page, x0, x1, y, value, size=9, color=DARK, center=True):
    runs = list(text_runs(value))
    length = sum(width for _, _, width in runs)
    if not length:
        return
    size = min(size, (x1-x0-4) / length)
    x = (x0+x1-length*size)/2 if center else x0
    for word, face, width in runs:
        page.insert_text((x, y), word, fontname=face, fontsize=size, color=color)
        x += width*size


TOP, BOTTOM, CELL, SIDE = 65, 129, 62, 23
ROLES = ("담당교사", "교 장")


def title(page):
    for x, word in ((222, "컴퓨터"), (278, "사용"), (317, "기안서")):
        page.insert_text((x, 46), word, fontname="korea", fontsize=17, render_mode=2,
                         border_width=.018, color=DARK, fill=DARK)
    page.draw_line((222,50), (368,50), color=DARK, width=.8)


def column_widths(headings, decisions):
    # Use spare space to the left before shrinking long names. Never displace the scan.
    if decisions is None:
        return [CELL] * len(headings)
    extra = []
    for heading, task in zip(headings, decisions):
        width = 8 + 8.5*sum(w for _, _, w in text_runs(heading))
        if task["state"] == "approved" and task["action"] == "approve":
            width = max(width, 6 + 7.6*sum(w for _, _, w in text_runs(task["signer"] + " 00.00")))
        extra.append(max(0, width-CELL))
    room = RIGHT - LEFT - SIDE - CELL*len(headings)
    scale = min(1, room / max(1, sum(extra)))
    return [CELL + scale*w for w in extra]


def grid(page, headings, decisions=None, top=TOP):
    """Traditional right-aligned approval box. The last two stages are fixed."""
    bottom = top + BOTTOM - TOP
    widths = column_widths(headings, decisions)
    left = RIGHT - SIDE - sum(widths)
    page.draw_rect((left,top,RIGHT,bottom), color=DARK, width=.65)
    divider = top + (24 if decisions is not None else 18)
    page.draw_line((left+SIDE, divider), (RIGHT, divider), color=DARK, width=.5)
    for char, y in zip("결재", (top+21, bottom-14)):
        label(page, left, left+SIDE, y, char, 10)
    end = left + SIDE
    for i, text in enumerate(headings):
        x, end = end, end + widths[i]
        page.draw_line((x,top), (x,bottom), color=DARK, width=.5)
        if decisions is not None and decisions[i]["kind"] == "subject":
            label(page, x+1, end-1, top+10, "과목담당", 8.5)
            label(page, x+2, end-2, top+20, text, 8.5)
        else:
            label(page, x+1, end-1, (top+divider)/2+3.5, text, 9.4)
        if decisions is None:
            continue
        task = decisions[i]
        if task["state"] != "approved" or task["action"] != "approve":
            continue
        if task["ink"]:
            page.insert_image((x+4,divider+3,end-4,bottom-13), stream=task["ink"])
        else:
            label(page, x, end, top+41, "전자 승인", 8.7, APPROVED)
        date = datetime.fromtimestamp(task["finished"], school_admin.SEOUL).strftime("%m.%d")
        label(page, x+1, end-1, bottom-5, task["signer"] + " " + date, 7.6, APPROVED)


def blank_header(page, count):
    title(page)
    grid(page, [f"과목담당 {i+1}" for i in range(count)] + list(ROLES))


def approval_grid(page, cells, tasks):
    # One school decision per subject, even for repeated activities and gaps.
    numbers = {}
    for index, subject in enumerate(cells, 1):
        if subject:
            numbers.setdefault(subject, []).append(str(index))
    names = list(numbers)
    # The older numbered layout supports eight distinct subjects per page.
    chunks = [names[i:i+4] for i in range(0, len(names), 4)] or [[]]
    for j, group in enumerate(chunks):
        headings = [",".join(numbers[name]) + "번 " + name for name in group]
        decisions = [tasks[("subject", name)] for name in group]
        if j == len(chunks)-1:
            headings.extend(ROLES)
            decisions.extend([tasks[("manager", "")], tasks[("principal", "")]])
        grid(page, headings, decisions, TOP + 70*j)
    return names, 70*(len(chunks)-1)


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
            with pdf.open() as sheet:
                p = sheet.new_page(width=595, height=842)
                title(p)
                names, offset = approval_grid(p, cells, tasks)
                if fixed:
                    # Both older and newer A4 forms share the same normalized body.
                    # Replace all teacher cells. Keep the handwritten leader signature.
                    area = pdf.Rect(0, 87, 595, 667)
                    p.show_pdf_page(area + (0,54,0,54), src, index, clip=area)
                else:
                    p.show_pdf_page(pdf.Rect(0, 140+offset, 595, 721), src, index)
                label(p, LEFT, 273, 741, state, 10, center=False)
                receipt = f'{doc["code"]} | {when} KST | {index+1}/{len(src)}'
                p.insert_text((RIGHT-pdf.get_text_length(receipt, fontsize=9), 741), receipt, fontsize=9, color=DARK)
                p.draw_line((LEFT,748), (RIGHT,748), color=DARK, width=.5)
                statuses = {"approved":"승인", "pending":"대기", "blocked":"미진행", "rejected":"거절"}
                summary = [name+" "+statuses[tasks[("subject",name)]["state"]] for name in names]
                for kind, role in (("manager","담당교사"), ("principal","교장")):
                    summary.append(role+" "+statuses[tasks[(kind,"")]["state"]])
                label(p, LEFT, RIGHT, 764, " / ".join(summary), 9, center=False)
                if doc["status"] == "approved":
                    expiry = datetime.fromtimestamp(doc["expires_at"], school_admin.SEOUL).strftime("%Y.%m.%d %H:%M")
                    label(p, LEFT, RIGHT, 784, "사용 기한  " + expiry + " (한국 시간) · 취소선과 거절된 과목은 제외", 9, APPROVED, False)
                else:
                    label(p, LEFT, RIGHT, 784, "대면 결재용 · 사용 허가서가 아닙니다.", 9.5, RED, False)
                label(p, LEFT, RIGHT, 800, "종이 서명은 온라인 결재 상태를 바꾸지 않습니다. 사용 전 최종 승인과 기한을 확인하세요.", 9, center=False)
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
        decisions = rows(con, """SELECT t.kind,t.subject,t.state,t.finished,e.action,
                                  coalesce(s.signer,u.label) signer,s.ink
            FROM approval_tasks t JOIN users u ON u.id=t.uid
            LEFT JOIN events e ON e.id=t.event_id AND e.doc=t.doc AND e.actor=t.uid
            LEFT JOIN subject_signatures s ON s.event_id=e.id
            WHERE t.doc=?""", (doc_id,))
    marked = school_reads.render_marks(body, lines, marks)
    result = compose(marked, doc, blocks, lines, {(t["kind"], t["subject"]): t for t in decisions}, images)
    with database() as con:
        current = lifecycle(con, flow.get(con, doc_id), user)
        school_reads.access(con, current, user)
        if (current["stamp"], current["status"]) != (doc["stamp"], doc["status"]):
            raise Issue("결재 상태가 바뀌었습니다. 다시 출력해 주세요.", 409)
    return result, doc
