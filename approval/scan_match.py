"""Resolve visible identity fields. Only a live lookup can establish ownership."""

from dataclasses import dataclass
import hashlib
import json

from . import identity, school_form as form
from .db import Issue, database

MISMATCH = "학생 이름과 학번이 명단과 일치하는지 확인하고 종이를 다시 스캔해 주세요."
NO_MATCH = "학교 명단에서 학번을 확인할 수 없습니다. 종이를 확인하고 다시 스캔해 주세요."


def one_edit(a, b):
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    if len(a) > len(b):
        a, b = b, a
    return len(a) + 1 == len(b) and any(a == b[:i] + b[i+1:] for i in range(len(b)))


def linked(name):
    # Existing CORE-linked accounts are hints only. Never probe a range of numbers.
    with database() as con:
        return [tuple(r) for r in con.execute(
            """SELECT login, core_student_id, label FROM users
               WHERE role='student' AND active=1 AND core_student_id IS NOT NULL
               AND login GLOB '[0-9][0-9][0-9][0-9]' ORDER BY login"""
        ) if form.comparable(r["label"]) == name]


def candidate(key, number, profile):
    # Bind the displayed choice to this queue entry, name and stable CORE identity.
    value = json.dumps([key, number, *profile[:2]]).encode()
    return {"number": number, "name": profile[1], "version": hashlib.sha256(value).hexdigest()}


@dataclass
class Match:
    number: str
    profile: tuple | None
    correction: str = ""
    observed: str = ""

    def suggestions(self, key, raw_number):
        if self.profile:
            options = [candidate(key, self.number, self.profile)]
        else:
            options = [candidate(key, n, (uid, label))
                       for n, uid, label in linked(form.comparable(self.observed))
                       if one_edit(raw_number, n)][:6]
        return {"field": self.correction, "number": raw_number, "name": self.observed,
                "search": self.profile is None, "candidates": options}

    def confirm(self, key, choice):
        if not self.profile or not self.correction or choice != candidate(key, self.number, self.profile):
            raise Issue("학생 후보가 일치하지 않습니다. 원본과 현재 명단을 다시 확인해 주세요.", 409)


def resolve(user, fields, reviewable, requested=None):
    """Allow a single uncertain field on a single page, with a second exact anchor."""
    raw = fields[0][0]
    student = user["role"] == "student"
    recover = reviewable and len(fields) == 1
    if any(n != raw for n, _, _ in fields) or (student and len(raw) == 4 and raw != user["login"]):
        raise Issue("기안서와 학생의 학번을 확인하고 종이를 다시 스캔해 주세요.")
    if requested is not None:
        requested = identity.student_number(requested)
    if len(raw) == 4:
        profile = ((user["core_student_id"], user["label"]) if student and identity.demo()
                   else identity.lookup(raw))
        if profile and profile[0]:
            if student and profile[0] != user["core_student_id"]:
                raise Issue("스캔과 로그인한 학생의 정보가 일치하지 않습니다.", 403)
            if requested is not None and requested != raw:
                raise Issue(MISMATCH)
            expected = form.comparable(profile[1])
            if not expected:
                raise Issue(NO_MATCH)
            for _, region, field in fields:
                observed = form.read_name(region, profile[1], field)
                seen = form.comparable(observed)
                if seen == expected:
                    continue
                if (not recover or min(len(seen), len(expected)) < 2 or not one_edit(seen, expected)
                        or any(uid != profile[0] for _, uid, _ in linked(seen))):
                    raise Issue(MISMATCH)
                return Match(raw, profile, "name", observed)
            return Match(raw, profile)
        if student or not recover:
            raise Issue(NO_MATCH)

    # One omitted digit, or a substitution yielding an unassigned number.
    # Only the signed-in student or an administrator's explicit choice is looked up.
    _, region, field = fields[0]
    number = user["login"] if student else requested
    if (not recover or (number and not one_edit(raw, number))
            or (student and requested is not None and requested != number)):
        raise Issue(MISMATCH)
    if number:
        profile = identity.lookup(number)
        if not profile or not profile[0]:
            raise Issue(NO_MATCH)
        if student and profile[0] != user["core_student_id"]:
            raise Issue(MISMATCH, 403)
        observed = form.read_name(region, profile[1], field)
        if not observed.strip() or form.comparable(observed) != form.comparable(profile[1]):
            raise Issue(MISMATCH)
        return Match(number, profile, "number", observed)
    observed = form.read_name(region)
    name = form.comparable(observed)
    if len(name) < 2 or not any(c.isalpha() for c in name):
        raise Issue(MISMATCH)
    if len(raw) == 4 and not any(one_edit(raw, n) for n, _, _ in linked(name)):
        raise Issue(NO_MATCH)
    return Match(raw, None, "number", observed)
