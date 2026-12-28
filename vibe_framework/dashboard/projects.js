(() => {
  "use strict";
  const byId = (id) => document.getElementById(id);
  const project = byId("project-filter");
  const range = byId("project-range");
  const date = byId("project-date");
  const status = byId("project-update");
  const sessionDialog = byId("codex-session-dialog");
  const sessionSort = byId("codex-session-sort");
  const token = new URLSearchParams(location.search).get("token");
  const fmt = new Intl.NumberFormat("vi-VN");
  const fmtDay = new Intl.DateTimeFormat("vi-VN", { day: "2-digit", month: "2-digit" });
  const fmtDate = new Intl.DateTimeFormat("vi-VN", { dateStyle: "short" });
  const fmtTime = new Intl.DateTimeFormat("vi-VN", { timeStyle: "medium" });
  const localDate = (day) => new Date(day + "T12:00:00");
  const number = (value) => value == null ? "—" : fmt.format(value);
  let data;
  let request = 0;
  let detailRequest;

  if (token) byId("framework-link").href = "/?token=" + encodeURIComponent(token);

  function element(tag, text, className) {
    const el = document.createElement(tag);
    if (text != null) el.textContent = text;
    if (className) el.className = className;
    return el;
  }

  function options(select, items, fallback) {
    const old = select.value;
    if (select.options.length === items.length && items.every(([id, label], i) =>
      select.options[i].value === id && select.options[i].text === label)) return;
    select.replaceChildren(...items.map(([id, label]) => new Option(label, id)));
    select.value = items.some(([id]) => id === old) ? old : fallback;
  }

  function summarize(projects, day) {
    const stats = { total: null, cached: null, changes: null };
    for (const item of projects) {
      const daily = item.daily[day];
      if (daily?.tokens) {
        stats.total = (stats.total ?? 0) + daily.tokens.total_tokens;
        stats.cached = (stats.cached ?? 0) + daily.tokens.cached_input_tokens;
      }
      if (item.observed_since && day >= item.observed_since) {
        stats.changes = (stats.changes ?? 0) + (daily?.changes ?? 0);
      }
    }
    return stats;
  }

  function describe(item) {
    if (!item) return "Chờ watch";
    if (item.state === "missing") return "Thiếu thư mục";
    if (item.state === "error") return "Lỗi kiểm tra";
    if (item.kind === "git") {
      return `${item.branch || "Git"} · ${number(item.changed_files)} tệp khác HEAD`;
    }
    return `${number(item.tracked_files)} tệp theo dõi`;
  }

  function chart(projects) {
    const points = data.dates.map((day) => summarize(projects, day).total);
    const max = Math.max(...points.map((value) => value ?? 0), 1);
    const plot = byId("project-chart");
    plot.dataset.days = String(data.dates.length);
    plot.replaceChildren(...data.dates.map((day, i) => {
      const value = points[i];
      const button = element("button", null, "project-bar");
      const label = fmtDate.format(localDate(day)) + " · " +
        (value == null ? "Chưa có số liệu" : number(value) + " token");
      button.type = "button";
      button.title = label;
      button.setAttribute("aria-label", label);
      button.setAttribute("aria-pressed", String(date.value === day));
      button.style.setProperty("--bar-height", (100 * (value ?? 0) / max) + "%");
      button.append(element("span"), element("span", fmtDay.format(localDate(day))));
      button.addEventListener("click", () => {
        date.value = day;
        renderDay(projects);
        for (const bar of plot.children) bar.setAttribute("aria-pressed", String(bar === button));
      });
      return button;
    }));
  }

  function projectRow(item) {
    const row = element("tr");
    const name = element("th", item.name);
    name.scope = "row";
    name.append(element("span", item.path, "project-path"));
    const current = element("td", describe(item.latest));
    if (item.latest?.head) current.append(element("span", item.latest.head.slice(0, 8), "project-path mono"));
    if (item.latest) current.title = fmtTime.format(new Date(item.latest.at));
    row.append(name, current);
    const daily = item.daily[date.value];
    const changes = item.observed_since && date.value >= item.observed_since ? daily?.changes ?? 0 : null;
    for (const field of ["input_tokens", "cached_input_tokens", "output_tokens", "total_tokens"]) {
      row.append(element("td", number(daily?.tokens?.[field])));
    }
    row.append(element("td", number(changes)));
    return row;
  }

  function activityItem({ name, event }) {
    const row = element("li", null, "project-event");
    const when = element("time", fmtTime.format(new Date(event.at)));
    when.dateTime = event.at;
    row.append(when, element("strong", name), document.createTextNode(" · " + describe(event)));
    if (event.head) row.append(document.createTextNode(" · " + event.head.slice(0, 8)));
    if (event.changed_paths?.length) {
      const details = element("details");
      const list = element("ul");
      const remaining = event.changed_files - event.changed_paths.length;
      details.append(element("summary", "Tệp khác HEAD tại thời điểm ghi nhận"));
      list.append(...event.changed_paths.map((path) => element("li", path, "mono")));
      if (remaining > 0) list.append(element("li", "Còn " + number(remaining) + " tệp"));
      details.append(list);
      row.append(details);
    }
    return row;
  }

  function renderDay(projects) {
    const stats = summarize(projects, date.value);
    byId("project-total").textContent = number(stats.total);
    byId("project-cached").textContent = number(stats.cached);
    byId("project-changes").textContent = number(stats.changes);
    const table = byId("project-table");
    table.replaceChildren(...projects.map(projectRow));
    if (!projects.length) {
      const empty = table.insertRow().insertCell();
      empty.colSpan = 7;
      empty.textContent = "Chưa có dự án đã đăng ký.";
    }
    const events = projects.flatMap((item) =>
      (item.daily[date.value]?.events || []).map((event) => ({ name: item.name, event })));
    events.sort((a, b) => Date.parse(b.event.at) - Date.parse(a.event.at));
    byId("project-activity").replaceChildren(...events.map(activityItem));
    byId("project-no-events").textContent = !events.length
      ? (stats.changes == null ? "Chưa có lịch sử watch cho ngày này." : "Không phát hiện thay đổi trong ngày.")
      : events.length < stats.changes ? `Hiển thị ${events.length} trên ${stats.changes} lần ghi nhận.` : "";
  }

  function requestLabel(request) {
    return request.preview || `Yêu cầu #${request.number} · Thiếu nội dung trong log`;
  }

  function requestLine(request) {
    const line = element("p", `${requestLabel(request)} · ${number(request.total_tokens)} token`, "project-request");
    if (request.multiple_messages) line.append(element("span", "Có thêm tin nhắn trong lượt", "project-path"));
    return line;
  }

  async function loadData(url, signal) {
    const response = await fetch(url, {
      headers: token ? { "X-Auth-Token": token } : {}, cache: "no-store", signal,
    });
    if (!response.ok) throw new Error(String(response.status));
    return response.json();
  }

  function detailRow(entry) {
    const row = element("tr");
    row.dataset.order = String(entry.number);
    if (entry.tokens?.total_tokens != null) row.dataset.tokens = String(entry.tokens.total_tokens);
    const name = element("th", entry.preview || "Thiếu nội dung trong log");
    name.scope = "row";
    const when = entry.started_at ? new Date(entry.started_at) : null;
    const timestamp = when ? ` · ${fmtDate.format(when)} ${fmtTime.format(when)}` : "";
    name.append(element("span", `Yêu cầu #${entry.number}${timestamp}`, "project-path"));
    if (entry.multiple_messages) name.append(element("span", "Có thêm tin nhắn trong lượt", "project-path"));
    row.append(name);
    for (const key of ["total_tokens", "input_tokens", "cached_input_tokens", "output_tokens"]) {
      row.append(element("td", number(entry.tokens?.[key])));
    }
    return row;
  }

  function sortSessionRows() {
    const body = byId("codex-session-requests");
    const mode = sessionSort.value;
    const rows = Array.from(body.rows).sort((left, right) => {
      const order = Number(left.dataset.order) - Number(right.dataset.order);
      if (mode === "order") return order;
      const a = left.dataset.tokens;
      const b = right.dataset.tokens;
      if (a == null || b == null) return Number(a == null) - Number(b == null) || order;
      return (mode === "asc" ? Number(a) - Number(b) : Number(b) - Number(a)) || order;
    });
    body.append(...rows);
  }

  async function openSession(item, session) {
    detailRequest?.abort();
    const controller = new AbortController();
    detailRequest = controller;
    const heading = byId("codex-session-title");
    const meta = byId("codex-session-meta");
    const message = byId("codex-session-status");
    const table = byId("codex-session-table");
    const toolbar = byId("codex-session-toolbar");
    const rows = byId("codex-session-requests");
    const original = byId("codex-session-original");
    const threadId = /^[\da-f]{8}(?:-[\da-f]{4}){3}-[\da-f]{12}$/i;
    original.hidden = !threadId.test(session.id);
    if (original.hidden) original.removeAttribute("href");
    else original.href = "codex://threads/" + session.id;
    heading.textContent = `Phiên Codex · ${item.name}`;
    meta.textContent = session.id;
    message.textContent = "Đang tải danh sách yêu cầu…";
    table.hidden = true;
    toolbar.hidden = true;
    rows.replaceChildren();
    sessionDialog.showModal();

    const params = new URLSearchParams({project: item.path, session: session.id, days: range.value});
    try {
      const details = await loadData("/api/projects/session?" + params, controller.signal);
      if (controller.signal.aborted || !sessionDialog.open) return;
      const first = fmtDate.format(localDate(details.dates[0]));
      const last = fmtDate.format(localDate(details.dates.at(-1)));
      meta.textContent = `${details.id} · ${first} – ${last}`;
      rows.replaceChildren(...details.requests.map(detailRow));
      sortSessionRows();
      table.hidden = !details.requests.length;
      toolbar.hidden = details.requests.length < 2;
      const summary = [`${number(details.total_tokens)} token trong khoảng đã chọn`];
      if (!details.requests.length) summary.push("Chưa tìm thấy yêu cầu trong log");
      if (details.requests.some((entry) => !entry.tokens)) summary.push("— là lượt thiếu số liệu");
      if (details.unattributed_tokens > 0) {
        summary.push(`${number(details.unattributed_tokens)} token chưa gắn được với yêu cầu`);
      }
      message.textContent = summary.join(" · ");
    } catch (error) {
      if (!controller.signal.aborted) {
        message.textContent = error.message === "404" ? "Không tìm thấy phiên trong log của dự án."
          : "Không tải được chi tiết phiên. Đóng cửa sổ và thử lại.";
      }
    }
  }

  function sessionRow(item, session) {
    const row = element("li", null, "project-ranked-session");
    const info = element("div");
    const label = element("strong", `Phiên ${session.id.slice(-8)}`, "mono");
    label.title = session.id;
    info.append(label, element("span", "Lần dùng cuối " + fmtDate.format(localDate(session.last_day)), "project-path"));
    info.append(session.top_request ? requestLine(session.top_request)
      : element("p", "Thiếu dữ liệu để xác định yêu cầu.", "project-hint"));
    const action = element("div", null, "project-session-action");
    const button = element("button", "Chi tiết phiên", "project-button");
    button.type = "button";
    button.setAttribute("aria-label", `Chi tiết phiên ${session.id.slice(-8)} · ${item.name}`);
    button.addEventListener("click", () => openSession(item, session));
    action.append(element("strong", number(session.total_tokens) + " token", "project-session-tokens"), button);
    const layout = element("div", null, "project-session-layout");
    layout.append(info, action);
    row.append(layout);
    return row;
  }

  function renderRankings(projects) {
    const start = fmtDate.format(localDate(data.dates[0]));
    const end = fmtDate.format(localDate(data.dates.at(-1)));
    byId("project-ranking-range").textContent = `${start} – ${end} · Tối đa 5 phiên mỗi dự án, theo tổng token`;
    const container = byId("project-rankings");
    container.replaceChildren(...projects.map((item) => {
      const card = element("article", null, "project-card project-ranking");
      card.append(element("h3", item.name), element("span", item.path, "project-path"));
      if (!item.top_sessions?.length) {
        card.append(element("p", "Chưa có số liệu phiên trong khoảng này.", "project-hint"));
        return card;
      }
      if (item.top_request) {
        const highlight = element("div", null, "project-top-request");
        highlight.append(element("h4", "Yêu cầu tốn nhất của dự án"), requestLine(item.top_request),
          element("span", `Phiên ${item.top_request.session_id.slice(-8)} · Yêu cầu #${item.top_request.number}`, "project-path mono"));
        card.append(highlight);
      }
      const sessions = element("ol", null, "project-ranked-sessions");
      sessions.append(...item.top_sessions.map((session) => sessionRow(item, session)));
      card.append(sessions);
      return card;
    }));
    if (!projects.length) container.append(element("p", "Chưa có dự án đã đăng ký.", "project-hint"));
  }

  function render() {
    if (!data) return;
    const projects = data.projects.filter((item) => !project.value || item.path === project.value);
    chart(projects);
    renderRankings(projects);
    renderDay(projects);
  }

  async function refresh() {
    const seq = ++request;
    try {
      const result = await loadData("/api/projects?days=" + range.value);
      if (seq !== request || sessionDialog.open) return;
      data = result;
      const names = new Map();
      for (const item of data.projects) names.set(item.name, (names.get(item.name) ?? 0) + 1);
      const choices = data.projects.map((item) => [item.path, names.get(item.name) > 1 ? item.path : item.name]);
      options(project, [["", "Tất cả dự án"], ...choices], "");
      options(date, data.dates.map((day) => [day, fmtDate.format(localDate(day))]), data.dates.at(-1));
      status.textContent = `${number(data.projects.length)} dự án · Cập nhật lúc ${fmtTime.format(new Date(data.updated_at))}`;
      render();
    } catch {
      if (seq !== request) return;
      status.textContent = "Không đọc được dữ liệu. Trang sẽ tự thử lại.";
      if (!data) byId("project-table").rows[0].cells[0].textContent = "Chưa tải được số liệu.";
    }
  }

  project.addEventListener("change", render);
  date.addEventListener("change", render);
  range.addEventListener("change", refresh);
  sessionSort.addEventListener("change", sortSessionRows);
  sessionDialog.addEventListener("close", () => {
    detailRequest?.abort();
    byId("codex-session-requests").replaceChildren();
  });
  refresh();
  setInterval(() => { if (!document.hidden && !sessionDialog.open) refresh(); }, 30000);
})();
