"""Standalone browser acceptance run with ephemeral fictional users and documents."""

import asyncio
import os

from aiohttp import web
from playwright.async_api import async_playwright, expect

from approval.web import app, ORIGIN
from tests.support import Fixture


async def check_scanner(page, button, fixture):
    import base64
    from http.server import ThreadingHTTPServer
    from threading import Thread
    import pymupdf
    from scripts.lobby_scanner import ADDRESS, make_handler

    images = []
    for title in ("Draft", "Computer Lab"):
        with pymupdf.open(stream=fixture.pdf(title=title), filetype="pdf") as doc:
            images.append(doc[0].get_pixmap(dpi=150).tobytes("jpeg"))
    final_page = images[-1]
    origin = await page.evaluate("location.origin")
    server = ThreadingHTTPServer(ADDRESS, make_handler(origin, lambda: images.pop(0)))
    worker = Thread(target=server.serve_forever)
    worker.start()
    posts = []
    page.on("request", lambda r: posts.append(r.post_data_json)
            if r.url == origin + "/api/docs" and r.method == "POST" else None)
    try:
        await expect(button("확인 후 제출")).to_be_disabled()
        await button("스캔 시작").click()
        preview = page.get_by_alt_text("제출 전 기안서 미리보기")
        await expect(preview).to_be_visible()
        first = await preview.get_attribute("src")
        await button("다시 스캔").click()
        await expect(preview).not_to_have_attribute("src", first)
        await expect(button("확인 후 제출")).to_be_enabled()
        assert not posts
        await button("확인 후 제출").click()
        await expect(page.locator("#toast")).to_contain_text("접수번호")
        await expect(preview).to_have_count(0)
        assert len(posts) == 1 and base64.b64decode(posts[0]["file"]) == final_page
    finally:
        server.shutdown()
        server.server_close()
        worker.join()


async def run():
    f = Fixture()
    application = app(worker=False)
    # Reserve a loopback port before constructing the same-origin form policy.
    import socket

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    origin = "http://127.0.0.1:" + str(sock.getsockname()[1])
    application[ORIGIN] = origin
    runner = web.AppRunner(application, access_log=None)
    await runner.setup()
    await web.SockSite(runner, sock).start()
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                executable_path=os.getenv("CHROMIUM_BIN"), args=["--no-sandbox"]
            )
            page = await browser.new_page(viewport={"width": 390, "height": 844})
            page.set_default_timeout(7000)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            await page.goto(origin)
            await expect(
                page.get_by_role("heading", name="기안서 진행 현황")
            ).to_be_visible()
            assert await page.evaluate(
                "document.documentElement.scrollWidth <= innerWidth"
            )

            def button(text):
                return page.get_by_role("button", name=text, exact=True)

            async def student(start):
                await button(start).click()
                await page.get_by_label("학번", exact=True).fill("2601")
                await page.get_by_label("PIN", exact=True).fill(f.pin)
                await button("로그인").click()

            async def staff(id, admin=False):
                await button("교직원 로그인").click()
                await page.get_by_label("접속 권한").select_option(
                    "admin" if admin else "staff"
                )
                await page.get_by_label("교직원 ID 또는 이메일").fill(id)
                await page.get_by_label("비밀번호", exact=True).fill(f.secret)
                await button("로그인").click()

            async def logout():
                await button("로그아웃").click()
                await expect(button("교직원 로그인")).to_be_visible()

            await student("기안서 제출")
            await button("기존 파일로 접수").click()
            await page.locator('input[type="file"]').set_input_files(
                {
                    "name": "Computer Lab.pdf",
                    "mimeType": "application/pdf",
                    "buffer": f.pdf(),
                }
            )
            await button("접수하기").click()
            await expect(
                page.get_by_role("heading", name="Computer Lab", exact=True)
            ).to_be_visible()
            await expect(page.get_by_alt_text("기안서 스캔 미리보기")).to_be_visible()
            await logout()
            await staff("teacher")
            await page.locator(".docrow").click()
            await button("수정 요청").click()
            await page.get_by_label("학생에게 전달할 사유").fill(
                "사용 시간을 적어 주세요."
            )
            await button("수정 요청 확정").click()
            await expect(
                page.get_by_role("heading", name="교직원 결재함")
            ).to_be_visible()
            await logout()
            await expect(page.get_by_text("사용 시간을 적어 주세요.")).to_have_count(0)
            await student("수정내용 확인하기")
            await page.locator(".docrow").click()
            await expect(page.get_by_text("사용 시간을 적어 주세요.")).to_be_visible()
            await button("스캔 위에 수정").click()
            await page.get_by_label("수정 도구").select_option("text")
            await page.get_by_label("글씨 삽입 문구").fill("시간 수정")
            await page.get_by_text("좌표로 수정 위치 입력").click()
            await button("표시 추가").click()
            await button("수정본 재제출").click()
            await expect(page.get_by_text("수정본 재제출 · 2601")).to_be_visible()
            await page.clock.install()
            await page.clock.fast_forward(121000)
            await expect(button("교직원 로그인")).to_be_visible()
            await expect(page.get_by_text("사용 시간을 적어 주세요.")).to_have_count(0)
            for person in ("teacher", "principal"):
                await staff(person)
                await page.locator(".docrow").click()
                await button("승인").click()
                await button("승인 확정").click()
                await expect(
                    page.get_by_role("heading", name="교직원 결재함")
                ).to_be_visible()
                await logout()
            await page.set_viewport_size({"width": 1280, "height": 850})
            await staff("office", admin=True)
            await page.locator(".docrow").click()
            link = page.get_by_role("link", name="승인본 출력 · 다운로드")
            res = await page.request.get(origin + await link.get_attribute("href"))
            assert res.ok and (await res.body()).startswith(b"%PDF")
            await button("목록으로").click()
            await button("운영 설정").click()
            await expect(
                page.get_by_role("heading", name="알림 전송 현황")
            ).to_be_visible()
            await logout()
            await student("기안서 제출")
            await button("기존 파일로 접수").click()
            receipts = []

            async def lose_first_two_responses(route):
                if route.request.method != "POST":
                    await route.continue_()
                    return
                response = await route.fetch()
                assert response.status == 201
                receipts.append(await response.json())
                if len(receipts) <= 2:
                    await route.fulfill(status=503, json={"error": "테스트 응답 지연"})
                else:
                    await route.fulfill(response=response)

            await page.route("**/api/docs", lose_first_two_responses)
            upload = page.locator('input[type="file"]')
            await upload.set_input_files(
                {
                    "name": "A.pdf",
                    "mimeType": "application/pdf",
                    "buffer": f.pdf(title="A"),
                }
            )
            for _ in range(2):
                await button("접수하기").click()
                await expect(page.get_by_role("alert")).to_have_text("테스트 응답 지연")
                await expect(button("접수하기")).to_be_enabled()
            await upload.set_input_files(
                {
                    "name": "B.pdf",
                    "mimeType": "application/pdf",
                    "buffer": f.pdf(title="B"),
                }
            )
            await button("접수하기").click()
            await expect(
                page.get_by_role("heading", name="B", exact=True)
            ).to_be_visible()
            assert (
                len(receipts) == 3
                and receipts[0] == receipts[1]
                and receipts[1] != receipts[2]
            )
            await logout()
            await staff("office", admin=True)
            await page.locator(".docrow").filter(has_text=receipts[2]["code"]).click()
            await button("학번·결재선 확인").click()
            await page.get_by_label("적용할 결재선").select_option("1")
            await button("결재 시작").click()
            await expect(button("학번·결재선 확인")).to_have_count(0)
            await logout()
            await staff("teacher")
            await page.locator(".docrow").filter(has_text=receipts[2]["code"]).click()
            await expect(button("승인")).to_be_visible()
            await logout()
            await page.unroute("**/api/docs")
            await student("기안서 제출")
            await check_scanner(page, button, f)
            assert not errors, errors
            await browser.close()
        print(
            "Browser acceptance passed: 390px and 1280px, private revision, idle clear, final PDF, "
            "retried and changed uploads, manual routing to reviewer."
        )
    finally:
        await runner.cleanup()
        f.close()


if __name__ == "__main__":
    asyncio.run(run())
