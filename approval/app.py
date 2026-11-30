import argparse
import asyncio
import hashlib
import os
import sqlite3
import uuid
from functools import partial
from pathlib import Path

from aiohttp import web

from .auth import Sessions, core_verify
from .documents import MAX_BYTES, annotate, ingest, page_image
from .notices import deliver, worker
from .store import Problem, Store, require

STATIC = Path(__file__).with_name("static")
COOKIE = "approval_session"


@web.middleware
async def policies(request, handler):
    try:
        if request.method != "GET":
            require(
                request.headers.get("X-DICS-Request") == "1",
                "허용되지 않은 요청입니다.",
                403,
            )
        response = await handler(request)
    except Problem as e:
        response = web.json_response({"error": str(e)}, status=e.status)
    except sqlite3.IntegrityError:
        response = web.json_response(
            {"error": "이미 등록된 항목이거나 등록 정보가 유효하지 않습니다."},
            status=409,
        )
    except (KeyError, TypeError, ValueError):
        response = web.json_response({"error": "입력값을 확인하세요."}, status=400)
    response.headers.update(
        {
            "Cache-Control": "no-store, private",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": "default-src 'self'; img-src 'self' blob:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
        }
    )
    return response


def make_app(store, verify=core_verify, demo=False, send=None):
    app = web.Application(middlewares=[policies], client_max_size=MAX_BYTES)
    sessions = Sessions(store, verify)
    app.cleanup_ctx.append(partial(worker, store, send))
    conversions = asyncio.Semaphore(2)

    def actor(r, touch=False):
        return sessions.actor(r.cookies.get(COOKIE), touch)

    async def static(r):
        path = r.path
        filename = {"/assets/app.js": "app.js", "/assets/style.css": "style.css"}.get(
            path, "index.html"
        )
        return web.Response(
            body=(STATIC / filename).read_bytes(),
            content_type={
                "html": "text/html",
                "js": "text/javascript",
                "css": "text/css",
            }[filename.split(".")[-1]],
            charset="utf-8",
        )

    async def board(r):
        return web.json_response(store.listing())

    async def login(r):
        d = await r.json()
        token, person = await sessions.login(
            d["mode"], d["login"], d["password"], r.remote or "unknown"
        )
        sessions.active.pop(r.cookies.get(COOKIE), None)
        response = web.json_response({"name": person["name"], "role": person["role"]})
        response.set_cookie(
            COOKIE, token, httponly=True, secure=not demo, samesite="Strict", path="/"
        )
        return response

    async def logout(r):
        sessions.active.pop(r.cookies.get(COOKIE), None)
        response = web.json_response({})
        response.del_cookie(COOKIE, path="/")
        return response

    async def touch(r):
        actor(r, True)
        return web.json_response({})

    async def listing(r):
        return web.json_response(store.listing(actor(r), r.query.get("q", "")))

    async def configuration(r):
        a = actor(r)
        result = store.config(a)
        with store.db() as db:
            result["mail_pending"] = db.execute(
                "SELECT count(*) FROM notices WHERE sent IS NULL"
            ).fetchone()[0]
            result["mail_retries"] = db.execute(
                "SELECT count(*) FROM notices WHERE sent IS NULL AND attempts>0"
            ).fetchone()[0]
        result["mail_enabled"] = send is not None
        return web.json_response(result)

    async def people(r):
        a = actor(r)
        store.admin(a)
        d = await r.json()
        store.add_person(
            a,
            str(uuid.UUID(d["id"])),
            d["role"],
            d["name"],
            d.get("number"),
            d.get("email"),
        )
        return web.json_response({}, status=201)

    async def routes(r):
        a = actor(r)
        d = await r.json()
        store.route(a, d["label"], d["members"])
        return web.json_response({})

    async def upload(r):
        a = actor(r)
        store.admin(a)
        attempt = r.headers.get("X-Intake-ID")
        if attempt:
            attempt = str(uuid.UUID(attempt))
        raw = await r.read()
        async with conversions:
            data, words = await asyncio.to_thread(
                ingest, raw, os.getenv("OCR_LANG", "kor+eng")
            )
        receipt = store.intake(
            actor(r), data, words, attempt, hashlib.sha256(raw).hexdigest()
        )
        return web.json_response({"receipt": receipt}, status=201)

    async def detail(r):
        return web.json_response(store.detail(actor(r), r.match_info["receipt"]))

    async def document(r):
        a = actor(r)
        receipt = r.match_info["receipt"]
        data, version = store.detail(a, receipt, file=True)
        require(str(version) == r.query.get("v"), "최신 버전을 다시 확인하세요.", 409)
        if "page" in r.query:
            async with conversions:
                png, count = await asyncio.to_thread(
                    page_image, data, int(r.query["page"])
                )
            latest = store.detail(actor(r), receipt)
            require(latest["version"] == version, "최신 버전을 다시 확인하세요.", 409)
            return web.Response(
                body=png, content_type="image/png", headers={"X-Pages": str(count)}
            )
        require(a["role"] != "student", "로비에서는 화면으로 확인하세요.", 403)
        return web.Response(
            body=data,
            content_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{receipt}-v{version}.pdf"'
            },
        )

    async def action(r):
        a = actor(r)
        receipt = r.match_info["receipt"]
        command = r.match_info["command"]
        d = await r.json()
        if command == "match":
            store.match(a, receipt, d["number"], d["label"])
        elif command == "decide":
            store.decide(
                a, receipt, d["version"], d["step"], d["action"], d.get("reason", "")
            )
        elif command == "revise":
            row = store.detail(a, receipt)
            require(row["can_edit"], "수정 권한이 없습니다.", 403)
            store.current(row, d["version"], d["step"])
            data, version = store.detail(a, receipt, file=True)
            require(version == d["version"], "최신 버전을 확인하세요.", 409)
            async with conversions:
                result = await asyncio.to_thread(annotate, data, d["marks"])
            store.revise(actor(r), receipt, d["version"], d["step"], result)
        else:
            raise Problem("요청 경로를 확인하세요.", 404)
        return web.json_response({})

    for path in ("/", "/staff", "/assets/app.js", "/assets/style.css"):
        app.router.add_get(path, static)
    for path, handler in [
        ("board", board),
        ("cases", listing),
        ("config", configuration),
        ("cases/{receipt}", detail),
        ("cases/{receipt}/document", document),
    ]:
        app.router.add_get("/api/" + path, handler)
    for path, handler in [
        ("login", login),
        ("logout", logout),
        ("touch", touch),
        ("people", people),
        ("routes", routes),
        ("cases", upload),
        ("cases/{receipt}/{command}", action),
    ]:
        app.router.add_post("/api/" + path, handler)
    return app


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["bootstrap", "serve", "demo"])
    parser.add_argument("--id", help="First administrator Core UUID")
    parser.add_argument("--email")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    demo = args.command == "demo"
    store = Store(
        "var/demo.sqlite3" if demo else os.getenv("APPROVAL_DB", "var/approval.sqlite3")
    )
    if args.command == "bootstrap":
        with store.db(True) as db:
            if db.execute("SELECT 1 FROM people WHERE role='admin'").fetchone():
                parser.error("An administrator is already registered.")
            if not args.id or not args.email or "@" not in args.email:
                parser.error("--id and --email are required.")
            db.execute(
                "INSERT INTO people VALUES (?,'admin','관리자',NULL,?)",
                (str(uuid.UUID(args.id)), args.email),
            )
        return
    if demo:
        from .demo import seed, verify

        seed(store)
        app = make_app(store, verify, demo=True)
    else:
        app = make_app(
            store,
            send=deliver
            if all(os.getenv(k) for k in ("SMTP_HOST", "SMTP_FROM", "PUBLIC_URL"))
            else None,
        )
    web.run_app(app, host="127.0.0.1", port=args.port, access_log=None)


if __name__ == "__main__":
    main()
