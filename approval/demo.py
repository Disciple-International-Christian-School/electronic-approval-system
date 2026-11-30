"""Fictional local walkthrough. Live authentication never calls this module."""

import hmac

ACCOUNTS = [
    (
        "00000000-0000-4000-8000-000000000001",
        "admin",
        "데모 관리자",
        None,
        "admin@example.test",
    ),
    (
        "00000000-0000-4000-8000-000000000002",
        "reviewer",
        "첫 번째 결재자",
        None,
        "first@example.test",
    ),
    (
        "00000000-0000-4000-8000-000000000003",
        "reviewer",
        "최종 결재자",
        None,
        "final@example.test",
    ),
    ("00000000-0000-4000-8000-000000000004", "student", "가상 학생", "9901", None),
]


def seed(store):
    with store.db(True) as db:
        db.executemany("INSERT OR IGNORE INTO people VALUES (?,?,?,?,?)", ACCOUNTS)
        db.execute(
            "INSERT OR IGNORE INTO routes VALUES (?,?)",
            ("컴퓨터실 사용", '["' + ACCOUNTS[1][0] + '","' + ACCOUNTS[2][0] + '"]'),
        )


async def verify(mode, login, password):
    for identity, role, _, number, email in ACCOUNTS:
        student = role == "student"
        if (
            (mode == "student") == student
            and login == (number or email)
            and hmac.compare_digest(
                password.encode(), b"123456" if student else b"demo-only"
            )
        ):
            return identity
