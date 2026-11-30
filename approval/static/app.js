"use strict";
const el = (id) => document.getElementById(id);
const content = el("content"),
  nav = el("navigation"),
  message = el("message");
const staff = location.pathname === "/staff";
const states = {
  submitted: "제출 완료",
  waiting: "승인 대기",
  changes: "수정 요청",
  approved: "승인 완료",
  rejected: "반려",
};
const actions = {
  submitted: "접수",
  routed: "결재선 배정",
  approve: "승인",
  changes: "수정 요청",
  reject: "반려",
  revised_from: "수정 전 버전",
  resubmitted: "수정본 제출",
};
let user = null,
  screen = "",
  epoch = 0,
  idleTimer,
  lastTouch = 0,
  query = "",
  filter = "";
let controller = new AbortController();
let pollDetail = null;
const esc = (s) =>
  String(s ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const badge = (state) =>
  '<span class="badge ' + esc(state) + '">' + esc(states[state]) + "</span>";
const button = (id, label, primary = false) =>
  '<button type="button" id="' +
  id +
  '" class="' +
  (primary ? "primary" : "") +
  '">' +
  label +
  "</button>";
const field = (label, input) => "<label>" + label + input + "</label>";
const input = (id, attrs = "") => '<input id="' + id + '" ' + attrs + ">";
const date = (ts) =>
  new Date(ts * 1000).toLocaleString("ko-KR", { timeZone: "Asia/Seoul" });
function catchError(error) {
  if (error.name !== "AbortError") message.textContent = error.message;
}
function on(id, fn, type = "click") {
  el(id)?.addEventListener(type, (e) => {
    if (type === "submit") e.preventDefault();
    Promise.resolve()
      .then(() => fn(e))
      .catch(catchError);
  });
}
function change(next) {
  controller.abort();
  controller = new AbortController();
  epoch++;
  screen = next;
  pollDetail = null;
  content.replaceChildren();
  message.textContent = "";
  nav.innerHTML = user
    ? "<span>" +
      esc(user.name) +
      "</span>" +
      button("exit", user.role === "student" ? "확인 종료" : "로그아웃")
    : staff
      ? '<a href="/">로비 현황</a>'
      : '<a href="/staff">교직원 로그인</a>';
  on("exit", leave);
}
async function api(path, options = {}) {
  const version = epoch;
  const headers = options.method
    ? { "X-DICS-Request": "1", ...options.headers }
    : {};
  if (options.body && typeof options.body === "string")
    headers["Content-Type"] = "application/json";
  const r = await fetch("/api/" + path, {
    ...options,
    headers,
    cache: "no-store",
    signal: controller.signal,
  });
  if (version !== epoch) throw new DOMException("Closed", "AbortError");
  if (!r.ok) {
    if (r.status === 401 && user) {
      await leave();
      throw new Error("인증 시간이 끝났습니다. 다시 로그인해 주세요.");
    }
    let d;
    try {
      d = await r.json();
    } catch {}
    const error = new Error(
      d?.error || "요청을 처리하지 못했습니다. 다시 확인하세요.",
    );
    error.status = r.status;
    throw error;
  }
  const result = options.image
    ? { blob: await r.blob(), pages: Number(r.headers.get("X-Pages")) }
    : await r.json();
  if (version !== epoch) throw new DOMException("Closed", "AbortError");
  return result;
}
const post = (path, data) =>
  api(path, { method: "POST", body: JSON.stringify(data) });
let leaving = null;
async function leave() {
  if (leaving) return leaving;
  clearTimeout(idleTimer);
  user = null;
  query = "";
  filter = "";
  change("closing");
  // Immediately clear private DOM and invalidate the token before enabling another login.
  leaving = fetch("/api/logout", {
    method: "POST",
    headers: { "X-DICS-Request": "1" },
    keepalive: true,
  })
    .catch(() => {})
    .finally(() => {
      leaving = null;
      if (staff) login();
      else board().catch(catchError);
    });
  return leaving;
}
function activity() {
  if (!user) return;
  clearTimeout(idleTimer);
  idleTimer = setTimeout(leave, user.role === "student" ? 90000 : 1800000);
  if (Date.now() - lastTouch > 15000) {
    lastTouch = Date.now();
    post("touch", {}).catch(catchError);
  }
}
for (const event of ["pointerdown", "keydown", "input"])
  document.addEventListener(event, activity);
document.addEventListener("visibilitychange", () => {
  if (document.hidden && user?.role === "student") leave();
});
window.addEventListener("pagehide", () => {
  if (user) {
    user = null;
    change("closed");
    fetch("/api/logout", {
      method: "POST",
      headers: { "X-DICS-Request": "1" },
      keepalive: true,
    }).catch(() => {});
  }
});
window.addEventListener("pageshow", (e) => {
  if (e.persisted) location.reload();
});
function table(rows, priv) {
  if (!rows.length) return '<p class="empty">표시할 기안서가 없습니다.</p>';
  return (
    '<div class="listwrap"><table class="list"><thead><tr><th>접수번호</th>' +
    (priv ? "<th>기안 유형</th>" : "") +
    "<th>진행 상태</th></tr></thead><tbody>" +
    rows
      .map(
        (r) =>
          '<tr><td class="code">' +
          (priv
            ? '<button type="button" data-case="' +
              esc(r.receipt) +
              '">' +
              esc(r.receipt) +
              "</button>"
            : esc(r.receipt)) +
          "</td>" +
          (priv
            ? "<td>" +
              esc(r.route || "매칭 대기") +
              (r.waiting_since && Date.now() / 1000 - r.waiting_since >= 7200
                ? " · 2시간 경과"
                : "") +
              "</td>"
            : "") +
          "<td>" +
          badge(r.state) +
          "</td></tr>",
      )
      .join("") +
    "</tbody></table></div>"
  );
}
async function board() {
  change("board");
  content.innerHTML =
    '<div class="toolbar"><h1>기안서 진행 현황</h1>' +
    button("private", "수정내용 확인하기", true) +
    '</div><p class="muted">접수번호로 현재 단계를 확인하세요.</p><section class="card" id="rows"></section>';
  on("private", login);
  await refresh();
}
async function refresh() {
  if (screen === "board") {
    el("rows").innerHTML = table(await api("board"), false);
    message.textContent = "";
  }
  if (screen === "list") {
    const searchQuery = query;
    const rows = await api("cases?q=" + encodeURIComponent(searchQuery));
    if (searchQuery !== query) return;
    el("rows").innerHTML = table(
      filter === "overdue"
        ? rows.filter(
            (r) =>
              r.waiting_since && Date.now() / 1000 - r.waiting_since >= 7200,
          )
        : filter
          ? rows.filter((r) => r.state === filter)
          : rows,
      true,
    );
  }
}
setInterval(() => {
  if (document.hidden) return;
  if (["board", "list"].includes(screen)) refresh().catch(catchError);
  else if (screen === "detail" && pollDetail) pollDetail().catch(catchError);
}, 5000);
content.addEventListener("click", (e) => {
  const id = e.target.closest("[data-case]")?.dataset.case;
  if (id) detail(id).catch(catchError);
});
function login() {
  change("login");
  content.innerHTML =
    '<section class="card login"><h1>' +
    (staff ? "교직원 로그인" : "내 기안서 확인") +
    '</h1><form id="credentials" autocomplete="off">' +
    field(
      staff ? "학교 이메일" : "학번",
      input(
        "login",
        staff
          ? 'type="email" required'
          : 'inputmode="numeric" pattern="[0-9]{4}" maxlength="4" required',
      ),
    ) +
    field(
      staff ? "비밀번호" : "PIN",
      input(
        "password",
        'type="password" autocomplete="off" required ' +
          (staff ? "" : 'inputmode="numeric" pattern="[0-9]{6}" maxlength="6"'),
      ),
    ) +
    '<div class="row"><button class="primary">로그인</button>' +
    (!staff ? button("back", "현황판으로") : "") +
    "</div></form></section>";
  on("back", board);
  el("login").focus();
  on(
    "credentials",
    async (e) => {
      const form = e.currentTarget || el("credentials");
      const login = el("login").value.trim(),
        password = el("password").value;
      el("password").value = "";
      form.querySelector("button").disabled = true;
      try {
        user = await post("login", {
          login,
          password,
          mode: staff ? "staff" : "student",
        });
        activity();
        await list();
      } finally {
        if (form.isConnected) form.querySelector("button").disabled = false;
      }
    },
    "submit",
  );
}
async function list() {
  change("list");
  content.innerHTML =
    '<div class="toolbar"><h1>' +
    (user.role === "admin"
      ? "기안서 관리"
      : user.role === "reviewer"
        ? "내 결재함"
        : "내 기안서") +
    "</h1>" +
    (user.role === "admin"
      ? button("settings", "접수 및 결재선 관리", true)
      : "") +
    '</div><section class="card"><div class="row">' +
    field(
      "검색",
      input(
        "search",
        'placeholder="접수번호 또는 기안 유형" value="' + esc(query) + '"',
      ),
    ) +
    field(
      "상태",
      '<select id="filter"><option value="">전체</option>' +
        (user.role === "student"
          ? ""
          : '<option value="overdue">2시간 이상 대기</option>') +
        Object.entries(states)
          .map(([k, v]) => '<option value="' + k + '">' + v + "</option>")
          .join("") +
        "</select>",
    ) +
    '</div><div id="rows"></div></section>';
  on("settings", admin);
  el("filter").value = filter;
  on(
    "search",
    async () => {
      query = el("search").value.trim();
      await refresh();
    },
    "input",
  );
  on(
    "filter",
    async () => {
      filter = el("filter").value;
      await refresh();
    },
    "change",
  );
  await refresh();
}
const opts = (rows, key, label) =>
  rows
    .map(
      (r) =>
        '<option value="' + esc(r[key]) + '">' + esc(label(r)) + "</option>",
    )
    .join("");
async function admin() {
  change("admin");
  const cfg = await api("config");
  content.innerHTML =
    '<div class="toolbar"><h1>접수 및 결재선 관리</h1>' +
    button("back", "기안 목록") +
    '</div><section class="card"><h2>스캔 접수</h2>' +
    '<form id="upload">' +
    field(
      "스캔본 · PDF, PNG, JPG",
      input("file", 'type="file" accept=".pdf,.jpg,.jpeg,.png" required'),
    ) +
    '<button class="primary">접수하기</button></form></section><div class="split"><section class="card"><h2>결재선 설정</h2><form id="route">' +
    field("기안 유형", input("label", 'maxlength="80" required')) +
    field(
      "다음 결재자",
      '<select id="member">' +
        opts(
          cfg.people.filter((p) => p.role !== "student"),
          "id",
          (p) => p.name,
        ) +
        "</select>",
    ) +
    '<div class="row">' +
    button("append", "순서에 추가") +
    button("undo", "마지막 삭제") +
    '</div><ol id="order"></ol><button>결재선 저장</button></form>' +
    "<h3>등록된 결재선</h3>" +
    cfg.routes
      .map(
        (r) =>
          "<p>" +
          esc(r.label) +
          " · " +
          esc(
            r.members
              .map((id) => cfg.people.find((p) => p.id === id)?.name)
              .join(" → "),
          ) +
          "</p>",
      )
      .join("") +
    "</section>" +
    '<section class="card"><h2>Core 계정 연결</h2><form id="person">' +
    field(
      "역할",
      '<select id="role"><option value="student">학생</option><option value="reviewer">결재자</option><option value="admin">관리자</option></select>',
    ) +
    field("DICS-Core 사용자 UUID", input("identity", "required")) +
    field("성명", input("name", "required")) +
    field("학생 학번 또는 교직원 알림 이메일", input("contact", "required")) +
    "<button>계정 등록</button></form></section></div>" +
    '<p class="muted">이메일 ' +
    (cfg.mail_enabled ? "연결 설정됨" : "설정 필요") +
    " · 대기 " +
    cfg.mail_pending +
    "건 · 재시도 " +
    cfg.mail_retries +
    "건</p>";
  on("back", list);
  let attempt = crypto.randomUUID();
  on(
    "file",
    () => {
      attempt = crypto.randomUUID();
    },
    "change",
  );
  on(
    "upload",
    async (e) => {
      const submit = el("upload").querySelector("button");
      submit.disabled = true;
      try {
        const d = await api("cases", {
          method: "POST",
          headers: { "X-Intake-ID": attempt },
          body: el("file").files[0],
        });
        await detail(d.receipt);
      } finally {
        submit.disabled = false;
      }
    },
    "submit",
  );
  const members = [];
  function showOrder() {
    el("order").innerHTML = members
      .map(
        (id) =>
          "<li>" + esc(cfg.people.find((p) => p.id === id)?.name) + "</li>",
      )
      .join("");
  }
  on("append", () => {
    const id = el("member").value;
    if (id && !members.includes(id)) members.push(id);
    showOrder();
  });
  on("undo", () => {
    members.pop();
    showOrder();
  });
  on(
    "route",
    async () => {
      await post("routes", { label: el("label").value, members });
      await admin();
      message.textContent = "결재선을 저장했습니다.";
    },
    "submit",
  );
  on(
    "person",
    async () => {
      const contact = el("contact").value.trim();
      await post("people", {
        id: el("identity").value.trim(),
        role: el("role").value,
        name: el("name").value,
        number: contact,
        email: contact,
      });
      await admin();
      message.textContent = "계정을 등록했습니다.";
    },
    "submit",
  );
}
async function detail(receipt) {
  change("detail");
  const key = "cases/" + encodeURIComponent(receipt),
    r = await api(key);
  const cfg =
    r.state === "submitted" && user.role === "admin"
      ? await api("config")
      : null;
  const version = { version: r.version, step: r.step };
  const file = key + "/document?v=" + r.version;
  content.innerHTML =
    '<div class="toolbar"><div><h1>' +
    esc(r.route || "기안서 접수") +
    '</h1><span class="code">' +
    esc(receipt) +
    "</span> · v" +
    r.version +
    " " +
    badge(r.state) +
    "</div>" +
    button("back", "목록으로") +
    "</div>" +
    '<div class="split"><section class="card"><h2>기안서</h2><div class="row">' +
    button("prev", "이전 쪽") +
    '<span id="pageNo"></span>' +
    button("next", "다음 쪽") +
    "</div>" +
    '<canvas id="page" aria-label="스캔본 페이지"></canvas>' +
    (r.can_edit
      ? '<details id="editor"><summary>취소선 · 글씨 삽입</summary><p class="help">취소선은 시작점과 끝점을 차례로 누르세요. 글씨는 삽입할 위치를 누르세요.</p>' +
        field(
          "수정 도구",
          '<select id="tool"><option value="strike">취소선</option><option value="text">글씨 삽입</option></select>',
        ) +
        field("삽입할 글씨", input("addition", 'maxlength="100"')) +
        '<div class="row">' +
        button("undo", "마지막 수정 취소") +
        button("save", "수정본 제출", true) +
        '</div><p class="help">저장하면 v' +
        (r.version + 1) +
        "으로 첫 단계부터 결재를 받습니다.</p></details>"
      : "") +
    (user.role !== "student"
      ? '<div class="row"><a class="button" href="/api/' +
        file +
        '">PDF 다운로드</a>' +
        button("print", "인쇄") +
        "</div>"
      : "") +
    "</section>" +
    "<div>" +
    (cfg
      ? '<section class="card"><h2>접수 정보 확인</h2><form id="match">' +
        field(
          "기안 학생",
          '<select id="number" required><option value="">학생 선택</option>' +
            opts(
              cfg.people.filter((p) => p.role === "student"),
              "student_no",
              (p) => p.student_no + " · " + p.name,
            ) +
            "</select>",
        ) +
        field(
          "결재선",
          '<select id="routeLabel" required><option value="">유형 선택</option>' +
            opts(cfg.routes, "label", (v) => v.label) +
            "</select>",
        ) +
        '<button class="primary">확인 후 배정</button></form></section>'
      : "") +
    (r.can_decide
      ? '<section class="card"><h2>결재 처리</h2>' +
        field(
          "처리 사유 · 수정 요청 및 반려 시 필수",
          '<textarea id="reason" maxlength="2000"></textarea>',
        ) +
        '<div class="row">' +
        button("approve", "승인", true) +
        button("changes", "수정 요청") +
        button("reject", "반려") +
        "</div></section>"
      : "") +
    '<section class="card"><h2>처리 이력</h2>' +
    (r.reviewer ? "<p>현재 결재자 · " + esc(r.reviewer) + "</p>" : "") +
    '<ol class="history">' +
    r.history
      .slice()
      .reverse()
      .map(
        (h) =>
          "<li><strong>" +
          esc(actions[h.action]) +
          "</strong> · v" +
          h.version +
          " · " +
          esc(h.actor) +
          "<br><small>" +
          date(h.ts) +
          "</small>" +
          (h.reason ? "<p>" + esc(h.reason) + "</p>" : "") +
          "</li>",
      )
      .join("") +
    "</ol></section></div></div>";
  on("back", list);
  on(
    "match",
    async () => {
      await post(key + "/match", {
        number: el("number").value,
        label: el("routeLabel").value,
      });
      await detail(receipt);
    },
    "submit",
  );
  const marks = [];
  let start = null,
    page = 0,
    pages = 1,
    image = null,
    busy = false;
  async function mutate(operation) {
    if (busy) return;
    busy = true;
    try {
      await operation();
      await list();
    } finally {
      busy = false;
    }
  }
  for (const action of ["approve", "changes", "reject"])
    on(action, () =>
      mutate(async () => {
        if (marks.length)
          throw new Error("작성 중인 수정을 제출하거나 취소한 뒤 결재하세요.");
        await post(key + "/decide", {
          ...version,
          action,
          reason: el("reason").value,
        });
      }),
    );
  const canvas = el("page"),
    ctx = canvas.getContext("2d");
  function point(e) {
    const rect = canvas.getBoundingClientRect();
    return {
      x: (e.clientX - rect.left) / rect.width,
      y: (e.clientY - rect.top) / rect.height,
    };
  }
  function draw() {
    if (!image) return;
    canvas.width = image.width;
    canvas.height = image.height;
    ctx.drawImage(image, 0, 0);
    const w = canvas.width,
      h = canvas.height,
      scale = Math.max(w, h) / 720;
    for (const m of marks.filter((m) => m.page === page)) {
      if (m.kind === "strike") {
        ctx.strokeStyle = "#a61915";
        ctx.lineWidth = 1.5 * scale;
        ctx.beginPath();
        ctx.moveTo(m.x * w, m.y * h);
        ctx.lineTo(m.end * w, m.y * h);
        ctx.stroke();
      } else {
        ctx.fillStyle = "#143687";
        ctx.font = 12 * scale + "px sans-serif";
        ctx.fillText(m.text, m.x * w, m.y * h);
      }
    }
    if (start) {
      ctx.fillStyle = "#a61915";
      ctx.beginPath();
      ctx.arc(start.x * w, start.y * h, 4, 0, Math.PI * 2);
      ctx.fill();
    }
    el("pageNo").textContent = page + 1 + " / " + pages + "쪽";
    el("prev").disabled = page === 0;
    el("next").disabled = page === pages - 1;
  }
  async function show(index) {
    if (index < 0 || index >= pages) return;
    const target = epoch;
    const img = await api(file + "&page=" + index, { image: true });
    const bitmap = await createImageBitmap(img.blob);
    if (epoch !== target) {
      bitmap.close();
      return;
    }
    image?.close();
    image = bitmap;
    pages = img.pages;
    page = index;
    start = null;
    draw();
  }
  on("prev", () => show(page - 1));
  on("next", () => show(page + 1));
  on("page", (e) => {
    if (!image || !el("editor")?.open) return;
    const p = point(e);
    if (el("tool").value === "strike") {
      if (!start) {
        start = p;
        draw();
        return;
      }
      marks.push({ ...start, end: p.x, page, kind: "strike" });
      start = null;
    } else {
      const text = el("addition").value.trim();
      if (!text) throw new Error("삽입할 글씨를 입력하세요.");
      marks.push({ ...p, page, kind: "text", text });
    }
    draw();
  });
  on(
    "tool",
    () => {
      start = null;
      draw();
    },
    "change",
  );
  on("undo", () => {
    if (start) start = null;
    else marks.pop();
    draw();
  });
  on("save", () => mutate(() => post(key + "/revise", { ...version, marks })));
  on("print", async () => {
    const target = epoch,
      area = document.createElement("div");
    area.id = "printPages";
    const urls = [];
    try {
      for (let i = 0; i < pages; i++) {
        const p = await api(file + "&page=" + i, { image: true });
        const img = document.createElement("img");
        img.src = URL.createObjectURL(p.blob);
        urls.push(img.src);
        await img.decode();
        area.append(img);
      }
      if (epoch === target) {
        content.append(area);
        window.print();
      }
    } finally {
      area.remove();
      urls.forEach((url) => URL.revokeObjectURL(url));
    }
  });
  await show(0);
  pollDetail = async () => {
    if (busy) return;
    try {
      const latest = await api(key);
      if (
        latest.state !== r.state ||
        latest.step !== r.step ||
        latest.version !== r.version
      ) {
        await detail(receipt);
        message.textContent = "결재 상태가 변경되어 최신 내용을 표시합니다.";
      }
    } catch (error) {
      if (error.status !== 403) throw error;
      await list();
      message.textContent = "결재 단계가 변경되었습니다.";
    }
  };
}
// A reload always begins at the public board or login, including after an unclean kiosk exit.
leave();
