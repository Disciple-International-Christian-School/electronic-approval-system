import asyncio
import logging
import os
import smtplib
import ssl
from email.message import EmailMessage


def deliver(address, receipt, kind):
    message = EmailMessage()
    message["From"] = os.environ["SMTP_FROM"]
    message["To"] = address
    message["Subject"] = (
        "DICS · 결재 대기 2시간 경과"
        if kind == "reminder"
        else "DICS · 기안서 결재 요청"
    )
    message.set_content(
        f"담당 결재 건 {receipt}을 확인해 주세요.\n{os.environ['PUBLIC_URL'].rstrip('/')}/staff"
    )
    with smtplib.SMTP(
        os.environ["SMTP_HOST"], int(os.getenv("SMTP_PORT", "587")), timeout=8
    ) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        if os.getenv("SMTP_USER"):
            smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        smtp.send_message(message)


def tick(store, send=None):
    now = int(store.clock())
    with store.db(True) as db:
        for row in db.execute(
            "SELECT receipt,version,step,state,members FROM cases WHERE state='waiting' AND waiting_since<=?",
            (now - 7200,),
        ):
            store.queue(db, row, "reminder")
        ids = [
            r[0]
            for r in db.execute(
                "SELECT id FROM notices WHERE sent IS NULL AND retry_at<=? ORDER BY id LIMIT 30",
                (now,),
            )
        ]
    for notice in ids:
        # Serialize the final assignment check with a decision; at most one bounded SMTP call per transaction.
        with store.db(True) as db:
            row = db.execute(
                "SELECT n.*,p.email FROM notices n JOIN people p ON p.id=n.recipient WHERE n.id=? AND sent IS NULL AND retry_at<=?",
                (notice, now),
            ).fetchone()
            if row is None:
                continue
            case = store.row(db, row["receipt"])
            if (store.assigned(case), case["version"], case["step"]) != (
                row["recipient"],
                row["version"],
                row["step"],
            ):
                db.execute("DELETE FROM notices WHERE id=?", (notice,))
            elif send:
                try:
                    send(row["email"], row["receipt"], row["kind"])
                except (OSError, smtplib.SMTPException, KeyError, ValueError):
                    delay = min(1800, 60 * 2 ** min(5, row["attempts"]))
                    db.execute(
                        "UPDATE notices SET attempts=attempts+1,retry_at=? WHERE id=?",
                        (now + delay, notice),
                    )
                else:
                    db.execute(
                        "UPDATE notices SET sent=?,attempts=attempts+1 WHERE id=?",
                        (int(store.clock()), notice),
                    )


async def worker(store, send, app):
    async def run():
        while True:
            try:
                await asyncio.to_thread(tick, store, send)
            except Exception:
                logging.getLogger(__name__).exception("Notification worker tick failed")
            await asyncio.sleep(30)

    task = asyncio.create_task(run())
    yield
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)
