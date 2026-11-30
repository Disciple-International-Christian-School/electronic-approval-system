import os
import re
import secrets
import time
from collections import deque
from urllib.parse import urlparse

from aiohttp import ClientError, ClientSession, ClientTimeout

from .store import Problem, require


async def core_verify(mode, login, password):
    base = os.getenv("CORE_URL", "").rstrip("/")
    key = os.getenv("CORE_PUBLISHABLE_KEY", "")
    require(
        urlparse(base).scheme == "https" and key,
        "DICS-Core 연결 설정이 필요합니다.",
        503,
    )
    email = login + "@sp.dics.kr" if mode == "student" else login
    try:
        async with ClientSession(timeout=ClientTimeout(total=10)) as client:
            async with client.post(
                base + "/auth/v1/token?grant_type=password",
                headers={"apikey": key},
                json={"email": email, "password": password},
                allow_redirects=False,
            ) as response:
                if response.status in (400, 401, 403):
                    return None
                require(
                    response.status == 200,
                    "DICS-Core 인증을 잠시 사용할 수 없습니다.",
                    503,
                )
                data = await response.json()
    except (TimeoutError, ClientError, ValueError) as exc:
        raise Problem("DICS-Core 연결을 확인하세요.", 503) from exc
    user = data.get("user") or {}
    if user.get("email", "").lower() == email.lower() and user.get(
        "email_confirmed_at"
    ):
        return user.get("id")


class Sessions:
    def __init__(self, store, verify, clock=time.monotonic):
        self.store = store
        self.verify = verify
        self.clock = clock
        self.active = {}
        self.attempts = {}

    async def login(self, mode, login, password, address):
        require(
            mode in ("student", "staff")
            and isinstance(login, str)
            and isinstance(password, str)
            and 0 < len(password) <= 256
            and 0 < len(login) <= 254,
            "로그인 값을 확인하세요.",
        )
        if mode == "student":
            require(
                re.fullmatch(r"[0-9]{4}", login)
                and re.fullmatch(r"[0-9]{6}", password),
                "학번 4자리와 PIN 6자리를 입력하세요.",
            )
        now = self.clock()
        self.attempts = {
            k: q for k, q in self.attempts.items() if q and q[-1] > now - 300
        }
        limits = [("address:" + address, 40), ("login:" + login.casefold(), 6)]
        queues = []
        for key, limit in limits:
            queue = self.attempts.setdefault(key, deque())
            while queue and queue[0] <= now - 300:
                queue.popleft()
            require(len(queue) < limit, "잠시 후 다시 시도하세요.", 429)
            queues.append(queue)
        for q in queues:
            q.append(now)
        identity = await self.verify(mode, login, password)
        actor = self.store.person(identity) if identity else None
        require(
            actor
            and (
                (
                    mode == "student"
                    and actor["role"] == "student"
                    and actor["student_no"] == login
                )
                or (mode == "staff" and actor["role"] in ("admin", "reviewer"))
            ),
            "계정 또는 등록 정보를 확인하세요.",
            401,
        )
        for q in queues:
            if now in q:
                q.remove(now)
        self.active = {
            k: v for k, v in self.active.items() if v[1] > now and v[2] > now
        }
        token = secrets.token_urlsafe(32)
        idle = 90 if mode == "student" else 1800
        self.active[token] = (
            actor["id"],
            now + idle,
            now + (600 if mode == "student" else 3600),
            idle,
        )
        return token, actor

    def actor(self, token, touch=False):
        record = self.active.get(token)
        now = self.clock()
        if not record or min(record[1], record[2]) <= now:
            self.active.pop(token, None)
            raise Problem("다시 로그인해 주세요.", 401)
        if touch:
            self.active[token] = (record[0], now + record[3], record[2], record[3])
        actor = self.store.person(record[0])
        require(actor, "계정 등록을 확인하세요.", 403)
        return actor
