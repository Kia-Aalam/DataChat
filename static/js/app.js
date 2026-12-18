const T = JSON.parse(document.getElementById("i18n").textContent);
const $ = (s) => document.querySelector(s);
const token = () => $("[name=csrfmiddlewaretoken]").value;
Chart.defaults.font.family = "Vazirmatn";

function el(tag, text, attrs = {}) {
  const node = document.createElement(tag);
  if (text !== null && text !== undefined) node.textContent = text;
  Object.entries(attrs).forEach(([k, v]) => node.setAttribute(k, v));
  return node;
}

async function api(url, options = {}) {
  let res;
  try {
    res = await fetch(url, { ...options, headers: { "X-CSRFToken": token(), ...options.headers } });
  } catch { throw new Error(T.network); }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (res.status === 429) throw new Error(T.throttled);
  if (!res.ok) throw new Error(data.detail || T.network);
  return data;
}

async function submit(form, label, task) {
  const status = form.querySelector(".status"), button = form.querySelector(".btn");
  status.textContent = label; status.className = "status"; button.disabled = true;
  try { await task(); status.textContent = ""; }
  catch (e) { status.textContent = e.message; status.classList.add("error"); }
  button.disabled = false;
}

const charts = {};
function draw(id, type, labels, values, label) {
  charts[id]?.destroy();
  charts[id] = new Chart(document.getElementById(id), {
    type,
    data: { labels, datasets: [{ label, data: values, borderColor: "#0b63e5", tension: 0.3,
      backgroundColor: type === "line" ? "rgba(11,99,229,.12)" : "#0b63e5", fill: type === "line" }] },
    options: { maintainAspectRatio: false, plugins: { legend: { display: false } } },
  });
}

const csvInput = $("#csv-file");
const updateFileName = () => {
  const name = csvInput?.files?.[0]?.name;
  if (name) $("#file-name").textContent = name;
};
csvInput?.addEventListener("change", updateFileName);
const dropzone = document.querySelector(".file-dropzone");
dropzone?.addEventListener("dragover", (event) => {
  event.preventDefault(); dropzone.classList.add("dragging");
});
dropzone?.addEventListener("dragleave", () => dropzone.classList.remove("dragging"));
dropzone?.addEventListener("drop", (event) => {
  event.preventDefault(); dropzone.classList.remove("dragging");
  if (event.dataTransfer?.files?.length && csvInput) {
    csvInput.files = event.dataTransfer.files;
    updateFileName();
  }
});

const sectionLinks = [...document.querySelectorAll(".sidebar [data-section]")];
const syncSectionLink = () => {
  const active = location.pathname === "/" ? (location.hash.slice(1) || "overview") : "";
  sectionLinks.forEach((link) => link.classList.toggle("on", active === link.dataset.section));
};
sectionLinks.forEach((link) => link.addEventListener("click", () => {
  sectionLinks.forEach((item) => item.classList.remove("on"));
  link.classList.add("on");
}));
window.addEventListener("hashchange", syncSectionLink);
syncSectionLink();

document.querySelectorAll(".profile-menu").forEach((menu) => {
  document.addEventListener("click", (event) => {
    if (!menu.contains(event.target)) menu.removeAttribute("open");
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") menu.removeAttribute("open");
  });
});

$("#search")?.addEventListener("input", (e) => {
  const q = e.target.value.trim().toLowerCase();
  document.querySelectorAll("tr[data-name], .sidebar a.sub").forEach((n) => {
    n.hidden = !(n.dataset.name || n.textContent.toLowerCase()).includes(q);
  });
});

if ($("#activity-data")) {
  const a = JSON.parse($("#activity-data").textContent);
  draw("activity", "line", a.labels, a.values, "");
}

$("#upload-form")?.addEventListener("submit", (e) => {
  e.preventDefault();
  submit(e.target, T.uploading, async () => {
    const data = await api("/api/datasets/", { method: "POST", body: new FormData(e.target) });
    location.href = `/datasets/${data.id}/`;
  });
});

document.querySelectorAll("[data-delete]").forEach((button) => {
  button.addEventListener("click", async () => {
    if (!button.dataset.armed) {  // first click arms, second deletes
      button.dataset.armed = "1"; button.textContent = T.delete; button.title = T.confirm;
      return;
    }
    try { await api(`/api/datasets/${button.dataset.delete}/`, { method: "DELETE" }); location.reload(); }
    catch (e) { button.textContent = e.message; }
  });
});

function show(q) {
  $("#answer").hidden = false;
  $("#q-text").textContent = q.text;
  $("#sql").textContent = q.sql; $("#sql-box").hidden = !q.sql;
  const ok = q.status === "success", result = q.result || { columns: [], rows: [] };
  $("#downloads").hidden = !ok;
  $("#csv").href = `/api/questions/${q.id}/csv/`;
  $("#pdf").href = `/questions/${q.id}/print/`;
  let note = "";
  if (q.status === "refused") note = `${T.refused} ${q.error_message}`;
  else if (!ok) note = q.error_message;
  else if (!result.rows.length) note = T.empty;
  else if (result.truncated) note = T.truncated;
  $("#q-note").textContent = note;
  const single = ok && result.rows.length === 1 && result.columns.length === 1;
  $("#big").textContent = single ? result.rows[0][0] : "";
  $("#table").replaceChildren();
  if (ok && !single && result.rows.length) {
    const table = el("table"), head = el("tr");
    result.columns.forEach((c) => head.append(el("th", c, { dir: "auto" })));
    table.append(head);
    result.rows.forEach((row) => {
      const tr = el("tr");
      row.forEach((v) => tr.append(el("td", v ?? "", { dir: "auto" })));
      table.append(tr);
    });
    $("#table").append(table);
  }
  $("#chart-box").hidden = !(ok && q.chart);
  if (ok && q.chart) {
    const x = result.columns.indexOf(q.chart.x), y = result.columns.indexOf(q.chart.y);
    draw("chart", q.chart.type, result.rows.map((r) => r[x]), result.rows.map((r) => r[y]), q.chart.y);
  }
}

const ask = $("#ask");
if (ask) {
  const url = `/api/datasets/${ask.dataset.id}/questions/`;
  let next = url;
  const item = (q) => {
    const li = el("li"), b = el("button", q.text, { dir: "auto", class: `link ${q.status}` });
    b.addEventListener("click", () => { show(q); $("#answer").scrollIntoView({ behavior: "smooth" }); });
    li.append(b); return li;
  };
  const load = async (reset) => {
    const page = await api(reset ? url : next);
    if (reset) $("#history").replaceChildren();
    page.results.forEach((q) => $("#history").append(item(q)));
    next = page.next; $("#more").hidden = !next;
    if (!page.count) $("#history").append(el("li", T.noHistory, { class: "muted" }));
  };
  $("#more").addEventListener("click", () => load(false));
  document.querySelectorAll(".chip").forEach((c) =>
    c.addEventListener("click", () => { ask.elements.text.value = c.textContent; }));
  ask.addEventListener("submit", (e) => {
    e.preventDefault();
    submit(ask, T.working, async () => {
      show(await api(url, { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: ask.elements.text.value }) }));
      await load(true);
    });
  });
  load(true);
}
