"use strict";

// Exports are generated in memory. Never persist school inputs in browser storage.
function download(name, text, mime = "application/json") {
  const url = URL.createObjectURL(new Blob([text], {type: mime}));
  const link = document.createElement("a");
  link.href = url;
  link.download = "WFLA-" + name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1500);
}
function csvValue(cell) {
  let s = cell.classList.contains("null") ? "" : cell.textContent;
  // Preserve signed numbers, but do not let a text field become a formula in Excel.
  if (/^\s*[=+\-@＝＋－＠]/.test(s) && !/^[+-]?\d+(\.\d+)?$/.test(s)) s = "'" + s;
  return '"' + s.replaceAll('"', '""') + '"';
}

for (const button of document.querySelectorAll("[data-csv]")) {
  button.addEventListener("click", () => {
    const rows = button.closest(".results").querySelector("table").rows;
    const csv = Array.from(rows, row => Array.from(row.cells, csvValue).join(",")).join("\r\n");
    download(button.dataset.csv + ".csv", "\ufeff" + csv + "\r\n", "text/csv;charset=utf-8");
  });
}
document.querySelector("[data-print]")?.addEventListener("click", () => window.print());
document.querySelector("[data-export]")?.addEventListener("click", event => {
  const data = JSON.parse(document.getElementById("output").textContent);
  download(event.currentTarget.dataset.export + "-results.json", JSON.stringify(data, null, 2));
});
document.querySelector("[data-save]")?.addEventListener("click", () => {
  download("input.json", document.getElementById("payload").value);
});

const labels = {
  stops:"交接点", weights:"半分钟权重", earliest:"最早开始", latest:"最晚完成", service:"交接秒数",
  start:"首站开始", delays:"整线偏移", transfer:"转场秒数", baseline:"原顺序", weight_start:"权重起点",
  sessions:"活动场次", students:"学生", choices:"志愿顺序", available:"可参加", limit:"上限", teacher:"教师",
  room:"房间", seats:"座位", reserved:"预留", equipment:"设备", when:"日期与起止", id:"代号", exams:"考试",
  minutes:"分钟", extra_minutes:"额外时间", starts:"可选开考时间", fixed:"固定", current:"当前", features:"设施",
  invigilators:"监考", qualified:"资格", rooms:"教室", windows:"可用时段", shifts:"岗位", people:"志愿者",
  preferred:"偏好", skills:"培训", cap:"上限分钟", agreed:"同意岗位", rest:"休息分钟", role:"岗位类型", need:"需求",
  courts:"球场", capacity:"容量", slots:"时段", supervised:"监督", split:"可分区", prime:"热门", rain:"雨停",
  locked:"已锁定", groups:"小组", requests:"申请", group:"组别", waited_weeks:"已等周数", prime_used:"已用热门",
  players:"人数", seed:"随机种子", gap_minutes:"连续考试间隔", notice_hours:"取消提前小时"
};
function element(tag, text, className) {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  if (className) e.className = className;
  return e;
}
function bindEditor(box) {
  const fields = document.getElementById("fields");
  function draw() {
    fields.replaceChildren();
    let data;
    try { data = JSON.parse(box.value); } catch { return; }
    if (data === null || Array.isArray(data) || typeof data !== "object") return;
    const sync = () => { box.value = JSON.stringify(data, null, 2); };
    function section(title, rows, keys, isList, names) {
      const panel = element("details");
      panel.append(element("summary", title));
      const scroll = element("div", undefined, "scroll");
      const table = element("table");
      scroll.append(table);
      panel.append(scroll);
      const head = table.createTHead().insertRow();
      if (names) head.append(element("th", "点位"));
      for (const key of keys) head.append(element("th", Object.hasOwn(labels, key) ? labels[key] : key));
      if (isList) head.append(element("th", "操作"));
      const body = table.createTBody();
      const samples = keys.map(key => rows.find(r => Object.hasOwn(r,key))?.[key]);
      function addRow(row, index) {
        const tr = body.insertRow();
        if (names) tr.insertCell().textContent = names[index];
        keys.forEach((key, i) => {
          const cell = tr.insertCell();
          const input = element("input");
          input.setAttribute("aria-label", title + " " + (index+1) + " " + key);
          const current = Object.hasOwn(row,key) ? row[key] : undefined;
          const type = typeof (current === undefined ? samples[i] : current);
          input.value = current === undefined ? "" : type === "string" ? current : JSON.stringify(current);
          input.style.minWidth = Math.min(420, Math.max(94, input.value.length * 9 + 40)) + "px";
          input.addEventListener("input", () => {
            try {
              if (!input.value) delete row[key];
              else {
                const value = type === "string" ? input.value : JSON.parse(input.value);
                if (typeof value !== type) throw Error();
                Object.defineProperty(row,key,{value, writable:true, configurable:true, enumerable:true});
              }
              input.setCustomValidity("");
              sync();
            } catch { input.setCustomValidity("请按示例格式填写，列表用中括号，文本项用英文双引号。"); }
          });
          cell.append(input);
        });
        if (isList) {
          const copy = element("button","复制行","ghost");
          copy.type = "button";
          copy.onclick = () => {
            const next = structuredClone(row);
            rows.push(next);
            addRow(next, rows.length-1);
            sync();
          };
          const remove = element("button","移除","ghost");
          remove.type = "button";
          remove.onclick = () => {
            if (rows.length === 1) return window.alert("清空整个列表请直接编辑 JSON。");
            rows.splice(rows.indexOf(row), 1);
            tr.remove();
            sync();
          };
          tr.insertCell().append(copy, remove);
        }
      }
      rows.forEach(addRow);
      fields.append(panel);
    }
    const top = Object.keys(data).filter(k => Object.hasOwn(labels,k) && (!Array.isArray(data[k]) ||
      data[k].every(v => typeof v !== "object")) && k !== "stops");
    if (top.length) section("基本设置", [data], top);
    for (const [k, value] of Object.entries(data)) {
      const stops = k === "stops" && value && typeof value === "object" && !Array.isArray(value);
      const rows = stops ? Object.values(value) : value;
      if (!Array.isArray(rows) || !rows.length || rows.length > 500 ||
          rows.some(v => v === null || typeof v !== "object" || Array.isArray(v))) continue;
      const keys = [...new Set(rows.flatMap(row => Object.keys(row)))];
      if (keys.length > 40) continue;
      section(Object.hasOwn(labels,k) ? labels[k] : k, rows, keys, !stops, stops && Object.keys(value));
    }
  }
  draw();
  box.addEventListener("input", () => fields.replaceChildren());
  box.addEventListener("change", draw);
}
const editor = document.getElementById("payload");
if (editor) bindEditor(editor);
