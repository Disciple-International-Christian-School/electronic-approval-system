import argparse
import getpass
import json
import os
import secrets
import subprocess
import sys
import tempfile
from uuid import uuid4
from pathlib import Path

from aiohttp import web

from . import admin, core, identity, school_intake, school_roster
from .db import Issue, database, hashed, initialize, required
from .web import app


def bootstrap(login):
    if not identity.demo():
        login = login.strip().lower()
        if not admin.personal_gmail(login):
            raise Issue("관리자의 개인 Gmail 주소를 입력해 주세요.")
        with database(True) as con:
            if con.execute("SELECT 1 FROM users WHERE role='admin' AND lower(email)=?", (login,)).fetchone():
                raise Issue("이미 등록된 관리자입니다.", 409)
            con.execute(
                "INSERT INTO users(role,login,label,email) VALUES('admin',?,?,?)",
                (login, "관리자", login),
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


DEMO_STUDENTS = (("2601", "가상학생 가"), ("2602", "가상학생 나"))


def check_scan(filename):
    """Run the paper reader against fictional students only, before normal DB startup."""
    from . import scan_match, scans, school_form

    path = Path(filename)
    try:
        with path.open("rb") as stream:
            raw = stream.read(scans.MAX_BYTES + 1)
    except OSError as exc:
        raise Issue("스캔 파일을 열 수 없습니다.") from exc
    if not raw or len(raw) > scans.MAX_BYTES:
        raise Issue("12MB 이하의 스캔 파일을 선택해 주세요.")
    try:
        available = subprocess.run(["tesseract", "--list-langs"], check=True, timeout=8,
                                   capture_output=True).stdout.splitlines()
    except (OSError, subprocess.SubprocessError) as exc:
        raise Issue("Tesseract 설치와 실행 경로를 확인해 주세요.") from exc
    if not {b"kor", b"eng"}.issubset(available):
        raise Issue("Tesseract 한국어(kor)와 영어(eng) 언어팩이 필요합니다.")
    print("인식 실험 · 가상 학생 전용 · 접수 및 알림 없음")
    review = []
    _, _, lines, fields = school_form.read_scan(raw, path.name, school_form.STANDARD_SUBJECTS, None, review)
    print("학생리더 서명 흔적", "확인 필요" if "signature" in review else "감지")
    for line in lines:
        print(f'{line["page"]+1}쪽 {line["row"]+1}번', line["subject"] or "과목 확인 필요")
    for page, (number, region, _) in enumerate(fields, 1):
        print(f"{page}쪽 학번·이름 판독", number, school_form.read_name(region) or "이름 미판독")
    with tempfile.TemporaryDirectory() as tmp:
        previous = {k: os.getenv(k) for k in ("DICS_DEMO", "DICS_DB")}
        try:
            os.environ.update(DICS_DEMO="1", DICS_DB=str(Path(tmp) / "check.sqlite3"))
            initialize()
            with database(True) as con:
                for number, label in DEMO_STUDENTS:
                    identity.remember(con, number, str(uuid4()), label)
            match = scan_match.resolve({"role": "admin"}, fields, True)
            if match.correction:
                print("학번 확인 필요" if match.correction == "number" else "이름 확인 필요")
                options = match.suggestions(0, fields[0][0])["candidates"]
                print("가상 학생 후보", ", ".join(c["number"] + " " + c["name"] for c in options) or "없음")
            else:
                print("가상 명부 일치", match.number, match.profile[1])
        finally:
            for key, value in previous.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value


def demo_seed():
    if not identity.demo():
        raise Issue("전용 데모 DB에서 DICS_DEMO=1로 실행해 주세요.")
    names = [
        ("admin", "office", "행정실"),
        *(("student", number, label) for number, label in DEMO_STUDENTS),
        ("staff", "subject", "과목 담당"),
        ("staff", "daehwan", "대환 선생님"),
        ("staff", "principal", "교장 선생님"),
        ("staff", "science", "과학 선생님"),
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
            for r in con.execute("SELECT id FROM users WHERE role='staff' AND login<>'science' ORDER BY id")
        ]
    admin.save_route(
        {"id": uid, "role": "admin"},
        {
            "name": "컴퓨터실 사용",
            "keywords": ["컴퓨터실 사용", "컴퓨터실 이용", "Computer Lab"],
            "steps": staff,
        },
    )
    school_roster.configure(
        {
            "manager": "daehwan",
            "principal": "principal",
            "students": {"2601": "2-1", "2602": "2-2"},
            "classes": {
                "2-1": {"수학": "subject", "과학": "science", "영어": "subject"},
                "2-2": {"수학": "science", "과학": "subject", "영어": "subject"},
            },
        }
    )
    print("로컬 데모용 신규 계정입니다. 이 출력은 개인적으로 보관하세요.")
    for row in passwords:
        print(*row)


def backup(dest):
    from .backups import snapshot

    snapshot(dest)
    print("백업 무결성 확인 완료")


def main():
    parser = argparse.ArgumentParser()
    subs = parser.add_subparsers(dest="cmd", required=True)
    serve = subs.add_parser("serve")
    serve.add_argument("--port", type=int, default=8080)
    serve.add_argument("--host", default="127.0.0.1")
    subs.add_parser("init")
    subs.add_parser("demo")
    subs.add_parser("check-scan", help="Read a fictional scan offline without filing").add_argument("file")
    subs.add_parser("check-core", help="Check the CORE interfaces without student data")
    add = subs.add_parser("admin")
    add.add_argument("login")
    back = subs.add_parser("backup")
    back.add_argument("destination")
    directory = subs.add_parser("configure-school")
    directory.add_argument("json_file")
    for command in ("print-form", "sample-scan"):
        form = subs.add_parser(command)
        form.add_argument("destination")
        if command == "print-form":
            form.add_argument("--layout", choices=("numbered", "blocks", "blocks-4"), default="numbered")
        form.add_argument("--student", required=(command == "sample-scan"))
    opt = parser.parse_args()
    if opt.cmd == "check-scan":
        return check_scan(opt.file)
    if opt.cmd == "check-core":
        core.check()
        print("DICS-CORE 인증 서버 접근 및 단건 조회 호출 확인. 실제 학생 로그인은 별도 검증이 필요합니다.")
        return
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
    elif opt.cmd == "configure-school":
        try:
            config = json.loads(Path(opt.json_file).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise Issue("학교 배정표 JSON 파일을 확인해 주세요.") from exc
        school_roster.configure(config)
    elif opt.cmd in ("print-form", "sample-scan"):
        user = {"role": "admin"}
        if opt.student:
            number = identity.student_number(opt.student)
            profile = identity.lookup(number)
            if not profile:
                raise Issue("학교 명단에 학생이 없습니다.")
            user = {"role": "student", "login": number, "label": profile[1]}
        body = (school_intake.fixture_scan(user) if opt.cmd == "sample-scan"
                else school_intake.template(user, opt.layout))
        with open(opt.destination, "xb") as output:
            output.write(body)
    elif opt.cmd == "backup":
        backup(opt.destination)


if __name__ == "__main__":
    try:
        main()
    except Issue as exc:
        sys.exit(str(exc))
