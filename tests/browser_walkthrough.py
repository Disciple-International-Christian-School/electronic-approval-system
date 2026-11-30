"""Run with python -m tests.browser_walkthrough, playwright and system Chromium."""

import asyncio
import os
import tempfile
from pathlib import Path

from aiohttp import web
from playwright.async_api import async_playwright

from approval.app import make_app
from approval.demo import seed, verify
from approval.store import Store
from tests.test_workflow import specimen


async def check():
    with tempfile.TemporaryDirectory() as temp:
        store = Store(Path(temp) / "browser.sqlite")
        seed(store)
        runner = web.AppRunner(make_app(store, verify, demo=True))
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        base = "http://127.0.0.1:" + str(runner.addresses[0][1])
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(
                    executable_path=os.getenv("CHROMIUM_PATH"), args=["--no-sandbox"]
                )
                errors = []

                async def open_page(path, mobile=False):
                    context = await browser.new_context(
                        viewport={"width": 390 if mobile else 1160, "height": 840}
                    )
                    page = await context.new_page()
                    page.set_default_timeout(6000)
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    await page.goto(base + path)
                    return page

                async def signin(page, login, pw):
                    await page.locator("#login").fill(login)
                    await page.locator("#password").fill(pw)
                    await page.get_by_role("button", name="로그인", exact=True).click()
                    await page.locator("#rows").wait_for()

                async def select(page, receipt):
                    await page.get_by_role("button", name=receipt, exact=True).click()
                    await page.locator("#pageNo", has_text="1 / 2").wait_for()

                admin = await open_page("/staff")
                await signin(admin, "admin@example.test", "demo-only")
                await admin.locator("#settings").click()
                await admin.locator("#file").set_input_files(
                    {
                        "name": "synthetic.pdf",
                        "mimeType": "application/pdf",
                        "buffer": specimen(pages=2),
                    }
                )
                await admin.get_by_role("button", name="접수하기").click()
                await admin.locator("#number").select_option("9901")
                await admin.locator("#routeLabel").select_option("컴퓨터실 사용")
                receipt = await admin.locator(".code").inner_text()
                await admin.get_by_role("button", name="확인 후 배정").click()
                await (
                    admin.locator(".history")
                    .get_by_text("결재선 배정", exact=True)
                    .wait_for()
                )
                a = await open_page("/staff", True)
                await signin(a, "first@example.test", "demo-only")
                await select(a, receipt)
                await a.locator("#reason").fill("종료 시간을 입력하세요")
                await a.locator("#changes").click()
                await a.locator("#rows").wait_for()
                lobby = await open_page("/")
                await lobby.get_by_text("수정 요청", exact=True).wait_for()
                assert "종료 시간" not in await lobby.locator("body").inner_text()
                await lobby.locator("#private").click()
                await signin(lobby, "9901", "123456")
                await select(lobby, receipt)
                await lobby.get_by_text("종료 시간을 입력하세요", exact=True).wait_for()
                await lobby.locator("#next").click()
                await lobby.locator("#pageNo", has_text="2 / 2").wait_for()
                await lobby.locator("#editor summary").click()
                canvas = lobby.locator("canvas")
                await canvas.click(position={"x": 60, "y": 95})
                await canvas.click(position={"x": 130, "y": 95})
                await lobby.locator("#tool").select_option("text")
                await lobby.locator("#addition").fill("오후 네 시")
                await canvas.click(position={"x": 120, "y": 150})
                await lobby.locator("#save").click()
                await lobby.locator("#rows").wait_for()
                await lobby.locator("#exit").click()
                await lobby.get_by_text("기안서 진행 현황").wait_for()
                assert (
                    await lobby.request.get(base + "/api/cases/" + receipt)
                ).status == 401
                assert "가상 학생" not in await lobby.locator("body").inner_text()
                await select(a, receipt)
                await a.locator("#approve").click()
                b = await open_page("/staff", True)
                await signin(b, "final@example.test", "demo-only")
                await select(b, receipt)
                await b.locator("#approve").click()
                await b.locator("#rows .approved").wait_for()
                await select(b, receipt)
                async with b.expect_download() as download:
                    await b.get_by_role("link", name="PDF 다운로드").click()
                assert (await download.value).suggested_filename == receipt + "-v2.pdf"
                assert not errors, errors
                await browser.close()
        finally:
            await runner.cleanup()
    print(
        "Passed desktop/mobile Chromium walkthrough, private logout, two-page edits and v2 archive download."
    )


if __name__ == "__main__":
    asyncio.run(check())
