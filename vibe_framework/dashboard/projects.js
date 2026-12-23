(() => {
  "use strict";
  const byId = (id) => document.getElementById(id);
  const project = byId("project-filter");
  const range = byId("project-range");
  const date = byId("project-date");
  const status = byId("project-update");
  const token = new URLSearchParams(location.search).get("token");
  const fmt = new Intl.NumberFormat("vi-VN");
  const fmtDay = new Intl.DateTimeFormat("vi-VN", { day: "2-digit", month: "2-digit" });
  const fmtDate = new Intl.DateTimeFormat("vi-VN", { dateStyle: "short" });
  const fmtTime = new Intl.DateTimeFormat("vi-VN", { timeStyle: "medium" });
  const localDate = (day) => new Date(day + "T12:00:00");
  const number = (value) => value == null ? "—" : fmt.format(value);
  let data;
  let request = 0;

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

  function render() {
    if (!data) return;
    const projects = data.projects.filter((item) => !project.value || item.path === project.value);
    chart(projects);
    renderDay(projects);
  }

  async function refresh() {
    const seq = ++request;
    try {
      const response = await fetch("/api/projects?days=" + range.value, {
        headers: token ? { "X-Auth-Token": token } : {}, cache: "no-store",
      });
      if (!response.ok) throw new Error(String(response.status));
      const result = await response.json();
      if (seq !== request) return;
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
  refresh();
  setInterval(() => { if (!document.hidden) refresh(); }, 30000);
})();
