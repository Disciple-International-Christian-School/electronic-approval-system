import argparse
import getpass
import os
import secrets
import sqlite3
import sys
from uuid import uuid4
from pathlib import Path

from aiohttp import web

from . import admin, identity
from .db import Issue, database, hashed, initialize, path, required
from .web import app


def bootstrap(login):
    if not identity.demo():
        if "@" not in login or login.lower().endswith("@sp.dics.kr"):
            raise Issue("학교 교직원 이메일을 입력해 주세요.")
        with database(True) as con:
            con.execute(
                "INSERT INTO users(role,login,label,email) VALUES('admin',?,?,?)",
                (login.lower(), login, login.lower()),
            )
        return
    password = getpass.getpass("관리자 비밀번호 (12자 이상): ")
    if len(password) < 12 or password != getpass.getpass("비밀번호 확인: "):
        raise Issue("비밀번호 길이와 재입력을 확인해 주세요.")
    with database(True) as con:
        if con.execute(
            "SELECT 1 FROM users WHERE role='admin' AND login=?", (login,)
        ).fetchone():
            raise Issue("이미 존재하는 관리자입니다.")
        con.execute(
            "INSERT INTO users(role,login,label,password) VALUES('admin',?,?,?)",
            (login, login, hashed(password)),
        )


def demo_seed():
    if not identity.demo():
        raise Issue("전용 데모 DB에서 DICS_DEMO=1로 실행해 주세요.")
    names = [
        ("admin", "office", "행정실"),
        ("student", "2601", "가상학생 가"),
        ("student", "2602", "가상학생 나"),
        ("staff", "subject", "과목 담당"),
        ("staff", "daehwan", "대환 선생님"),
        ("staff", "principal", "교장 선생님"),
    ]
    passwords = []
    with database(True) as con:
        if con.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            raise Issue("기존 데이터가 있습니다. 새 데모 DB를 지정해 주세요.")
        for role, login, label in names:
            password = (
                secrets.token_urlsafe(12)
                if role != "student"
                else str(secrets.randbelow(900000) + 100000)
            )
            con.execute(
                "INSERT INTO users(role,login,label,password,email,core_student_id) VALUES(?,?,?,?,?,?)",
                (
                    role,
                    login,
                    label,
                    hashed(password),
                    "",
                    str(uuid4()) if role == "student" else None,
                ),
            )
            passwords.append((role, login, password))
        uid = con.execute("SELECT id FROM users WHERE role='admin'").fetchone()[0]
        staff = [
            r[0]
            for r in con.execute("SELECT id FROM users WHERE role='staff' ORDER BY id")
        ]
    admin.save_route(
        {"id": uid, "role": "admin"},
        {
            "name": "컴퓨터실 사용",
            "keywords": ["컴퓨터실 사용", "컴퓨터실 이용", "Computer Lab"],
            "steps": staff,
        },
    )
    print("로컬 데모용 신규 계정입니다. 이 출력은 개인적으로 보관하세요.")
    for row in passwords:
        print(*row)


def backup(dest):
    target = Path(dest)
    # Exclusive creation prevents replacement of an existing backup or live DB.
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        with sqlite3.connect(path()) as src, sqlite3.connect(target) as out:
            src.backup(out)
            if (
                out.execute("PRAGMA integrity_check").fetchone()[0] != "ok"
                or out.execute("PRAGMA foreign_key_check").fetchone()
            ):
                raise RuntimeError("백업 무결성 확인 실패")
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    print("백업 무결성 확인 완료")


def main():
    parser = argparse.ArgumentParser()
    subs = parser.add_subparsers(dest="cmd", required=True)
    serve = subs.add_parser("serve")
    serve.add_argument("--port", type=int, default=8080)
    serve.add_argument("--host", default="127.0.0.1")
    subs.add_parser("init")
    subs.add_parser("demo")
    add = subs.add_parser("admin")
    add.add_argument("login")
    back = subs.add_parser("backup")
    back.add_argument("destination")
    opt = parser.parse_args()
    initialize()
    if opt.cmd == "serve":
        if opt.host not in ("127.0.0.1", "localhost", "::1") and (
            identity.demo() or not os.getenv("APP_ORIGIN", "").startswith("https://")
        ):
            raise Issue("외부 바인딩은 운영 HTTPS 원점이 필요합니다.")
        web.run_app(
            app(os.getenv("APP_ORIGIN", f"http://127.0.0.1:{opt.port}")),
            host=opt.host,
            port=opt.port,
            access_log=None,
        )
    elif opt.cmd == "admin":
        bootstrap(required(opt.login, "관리자 ID", 64))
    elif opt.cmd == "demo":
        demo_seed()
    elif opt.cmd == "backup":
        backup(opt.destination)


if __name__ == "__main__":
    try:
        main()
    except Issue as exc:
        sys.exit(str(exc))
