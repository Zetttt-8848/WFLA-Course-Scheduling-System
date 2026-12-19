"use strict";

(() => {
  const el = id => document.getElementById(id);
  if (!el("repair-workbench")) return;
  el("repair-demo").addEventListener("submit", event => {
    const button = event.currentTarget.querySelector("button");
    button.disabled = true;
    button.textContent = "正在生成演示课表…";
  });
  if (!el("repair-catalog")) return;

  const {days, periods, rooms, teachers, lessons, earliest=0, protectedIds=[]} = JSON.parse(el("repair-catalog").textContent);
  const timetable = lessons.slice().sort((a, b) => a.start - b.start || a.room.localeCompare(b.room));
  const byId = new Map(timetable.map(lesson => [lesson.id, lesson]));
  const slots = Array.from({length: days * periods}, () => []);
  for (const lesson of timetable) {
    for (let j = 0; j < lesson.duration; j++) slots[lesson.start + j].push(lesson);
  }
  const outages = new Map();
  const frozen = new Set(protectedIds);
  const inherited = new Set(protectedIds);
  const slotKey = (day, period) => (day - 1) * periods + period - 1;
  const weekday = slot => Math.floor(slot / periods) + 1;
  const periodNo = slot => slot % periods + 1;
  const dayName = d => d <= 7 ? "周" + "一二三四五六日"[d - 1] : "第 " + d + " 天";
  const time = (start, duration = 1) => dayName(weekday(start)) + " 第 " + periodNo(start) +
    (duration > 1 ? "–" + (periodNo(start) + duration - 1) : "") + " 节";
  const lessonName = l => time(l.start, l.duration) + " · " + l.room + " · " + l.id;
  const success = report => report && ["OPTIMAL", "FEASIBLE"].includes(report.status);
  let selected = 0;
  let pending = null;

  function node(tag, text, className) {
    const n = document.createElement(tag);
    if (text != null) n.textContent = text;
    if (className) n.className = className;
    return n;
  }

  function action(text, label, fn, className = "link") {
    const button = node("button", text, className);
    button.type = "button";
    button.setAttribute("aria-label", label);
    button.addEventListener("click", fn);
    return button;
  }

  function setOptions(id, records, label = String, value = String) {
    el(id).replaceChildren(...records.map(r => new Option(label(r), value(r))));
    el(id).disabled = !records.length;
  }

  function resources() {
    setOptions("outage-resource", el("outage-kind").value === "room" ? rooms : teachers);
    el("outage-add").disabled = el("outage-resource").disabled;
  }

  function clearPreview() {
    if (pending) pending.abort();
    pending = null;
    el("repair-result").hidden = true;
    el("repair-status").replaceChildren();
    el("repair-result").removeAttribute("aria-busy");
    el("repair-preview").disabled = !outages.size;
    el("repair-actions").querySelectorAll("input[name=ticket],button").forEach(control => {
      if (control.name === "ticket") control.value = "";
      control.disabled = true;
    });
  }

  function addOutage(kind, resource, slot) {
    const item = {kind, resource, day: weekday(slot), period: periodNo(slot)};
    outages.set(JSON.stringify(item), item);
  }

  // Merge adjacent periods only for display. Send one weekly ban per resource and slot.
  function renderOutages() {
    const list = el("outages");
    list.replaceChildren();
    const ranges = [];
    const sorted = [...outages].sort(([,a], [,b]) =>
      a.kind.localeCompare(b.kind) || a.resource.localeCompare(b.resource) || a.day - b.day || a.period - b.period);
    for (const [key, item] of sorted) {
      const last = ranges.at(-1);
      if (last && item.kind === last.kind && item.resource === last.resource &&
          item.day === last.day && item.period === last.end + 1) {
        last.end++;
        last.keys.push(key);
      } else ranges.push({...item, end: item.period, keys: [key]});
    }
    for (const r of ranges) {
      const row = node("li");
      const identity = (r.kind === "room" ? "教室 " : "教师 ") + r.resource;
      const when = time(slotKey(r.day, r.period), r.end - r.period + 1);
      const info = node("span", identity);
      info.append(node("small", when));
      row.append(info, action("移除", "移除 " + identity + " " + when, () => {
        r.keys.forEach(key => outages.delete(key));
        refresh();
      }));
      list.append(row);
    }
    el("clear-outages").disabled = !ranges.length;
    el("outage-hint").textContent = ranges.length ?
      "共 " + ranges.length + " 段，" + outages.size + " 个资源节次。相邻时段已合并。" :
      "可同时添加多个时段，起止节都计入。";
  }

  function toggleLock(id) {
    if (inherited.has(id)) return;
    if (frozen.has(id)) frozen.delete(id);
    else frozen.add(id);
    refresh();
  }

  function renderLocks(affected) {
    el("locks").replaceChildren();
    el("lock-count").textContent = frozen.size;
    const previous = el("lock-lesson").value;
    setOptions("lock-lesson", timetable.filter(l => !frozen.has(l.id)), lessonName, l => l.id);
    if (previous && !frozen.has(previous)) el("lock-lesson").value = previous;
    el("lock-add").disabled = el("lock-lesson").disabled;
    for (const id of frozen) {
      const row = node("li");
      row.append(node("span", lessonName(byId.get(id))), inherited.has(id) ? node("small","已封存") :
                 action("解锁", "解锁 " + id, () => toggleLock(id)));
      el("locks").append(row);
    }
    const blocked = [...frozen].filter(id => affected.has(id));
    const teacherConflict = el("repair-scope").value === "room" &&
      [...outages.values()].some(b => b.kind === "teacher" &&
        slots[slotKey(b.day, b.period)].some(l => l.teacher === b.resource));
    el("lock-warning").hidden = !blocked.length && !teacherConflict;
    el("lock-warning").textContent = blocked.length ?
      "停用时段与已锁定课次重叠，请核对 " + blocked.join("、") + "。" :
      "教师在原时段无法到岗，仅换教室无法解决。可尝试当天或全周调整。";
  }

  function inspect(slot) {
    selected = slot;
    el("slot-map").querySelectorAll("button").forEach((b, i) => b.setAttribute("aria-pressed", String(i === slot)));
    el("slot-heading").textContent = time(slot) + " · " + slots[slot].length + " 个课次";
    const panel = el("slot-detail");
    panel.replaceChildren();
    if (!slots[slot].length) panel.append(node("p", "原课表在这一节没有学科课次。"));
    for (const lesson of slots[slot]) {
      const {id, room, teacher, size, duration} = lesson;
      const row = node("div", null, "rp-slot-row");
      const choose = action(id, "选择 " + id + " 演练", () => {
        clearPreview();
        el("repair-lesson").value = id;
        chooseLesson();
        el("repair-lesson").focus();
      });
      const info = node("div");
      info.append(choose, node("small", teacher + " · " + size + " 人" + (duration > 1 ? " · 连堂" : "")));
      const locked = frozen.has(id);
      const toggle = action(locked ? "解锁" : "锁定", (locked ? "解锁 " : "锁定 ") + id, () => toggleLock(id));
      if (inherited.has(id)) {
        toggle.disabled = true;
        toggle.textContent = "已封存";
        toggle.setAttribute("aria-label", "已封存 " + id);
      }
      const hit = [...outages.values()].some(item =>
        slotKey(item.day, item.period) === slot && lesson[item.kind] === item.resource);
      row.append(node("strong", room), info);
      if (hit) row.append(node("span", "直接影响", "rp-hit"));
      row.append(toggle);
      panel.append(row);
    }
  }

  function renderMap() {
    const map = el("slot-map");
    map.replaceChildren(node("span", "节次"));
    map.style.setProperty("--periods", periods);
    for (let p = 1; p <= periods; p++) map.append(node("span", p));
    const marked = new Set(), affected = new Set();
    for (const o of outages.values()) {
      const slot = slotKey(o.day, o.period);
      marked.add(slot);
      for (const l of slots[slot]) if (l[o.kind] === o.resource) affected.add(l.id);
    }
    const peak = Math.max(1, ...slots.map(items => items.length));
    slots.forEach((items, i) => {
      if (periodNo(i) === 1) map.append(node("span", dayName(weekday(i))));
      const label = time(i) + "，" + items.length + " 个课次" + (marked.has(i) ? "，含停用时段" : "");
      const level = Math.ceil(items.length * 4 / peak);
      const cell = action(items.length || "·", label, () => inspect(i), marked.has(i) ? "rp-blocked" : "rp-load-" + level);
      cell.title = label;
      map.append(cell);
    });
    el("impact-summary").textContent = outages.size ?
      "停用覆盖 " + marked.size + " 个节次，直接影响 " + affected.size + " 个学科课次。" :
      days + " 天 · " + lessons.length + " 个学科课次 · " + teachers.length + " 位教师 · " + rooms.length + " 间教室";
    inspect(selected);
    return affected;
  }

  function refresh() {
    clearPreview();
    renderOutages();
    renderLocks(renderMap());
    el("preview-guide").textContent = outages.size ?
      "仅对清单中的停用时段试排。预览不写入原表。" : "先加入停用时段，或用上方课次演练。";
  }

  function chooseLesson() {
    const l = byId.get(el("repair-lesson").value);
    if (!l) {
      el("lesson-info").textContent = "没有可演练的学科课次";
      el("repair-room-example").disabled = el("repair-teacher-example").disabled = true;
      return;
    }
    el("lesson-info").textContent = "教师 " + l.teacher + "　·　" + l.size + " 人　·　" + l.duration + " 节课";
    el("lock-lesson").value = frozen.has(l.id) ? el("lock-lesson").value : l.id;
    inspect(l.start);
  }

  function example(kind) {
    const lesson = byId.get(el("repair-lesson").value);
    outages.clear();
    for (let j = 0; j < lesson.duration; j++) addOutage(kind, lesson[kind], lesson.start + j);
    el("outage-kind").value = kind;
    resources();
    el("outage-resource").value = lesson[kind];
    el("outage-day").value = weekday(lesson.start);
    el("outage-from").value = periodNo(lesson.start);
    el("outage-to").value = periodNo(lesson.start) + lesson.duration - 1;
    selected = lesson.start;
    refresh();
    preview();
  }

  const statusNames = {OPTIMAL:"已证最优", FEASIBLE:"可行", INFEASIBLE:"无解", UNKNOWN:"未确定"};
  function comparison(name, report, preferred) {
    const row = node("div", null, preferred ? "rp-method rp-preferred" : "rp-method");
    const label = node("div");
    label.append(node("b", name), node("span", statusNames[report?.status] || "未计算"));
    row.append(label);
    for (const [key, title] of [["retimed", "调时课次"], ["changed", "变动课次"],
                                ["student_periods", "学生课时"], ["distance", "位移节数"]]) {
      const cell = node("div");
      cell.append(node("small", title), node("strong", success(report) ? report.metrics[key] : "—"));
      row.append(cell);
    }
    return row;
  }

  function changeRow(change) {
    const lesson = byId.get(change.id);
    const row = node("div", null, "rp-change");
    const desc = node("div", null, "rp-change-label");
    desc.append(node("span", change.direct ? "直接影响" : "配合调整", change.direct ? "rp-hit" : "rp-moved"),
      node("strong", change.id), node("small", lesson.teacher + " · " + lesson.size + " 人"));
    function position(start, room, before) {
      const group = node("div", null, "rp-position");
      group.append(node("small", before ? "原安排" : "新安排"));
      const times = node("span", time(start, lesson.duration));
      const place = node("strong", room);
      if (!before && start !== change.old_start) times.className = "rp-new";
      if (!before && room !== change.old_room) place.className = "rp-new";
      group.append(times, place);
      return group;
    }
    row.append(desc, position(change.old_start, change.old_room, true), node("span", "→", "rp-arrow"),
      position(change.start, change.room, false));
    return row;
  }

  function showResult({report, direct, ticket}) {
    const ok = success(report);
    const title = ok ? (report.metrics.changed ? "候选课表" : "无需改动课次") :
      report.status === "INFEASIBLE" ? "当前条件下无解" : "暂未得到可行方案";
    el("repair-result-title").textContent = title;
    el("audit-state").textContent = ok ? "已通过独立审计" : "未生成可保存副本";
    el("audit-state").classList.toggle("rp-failed", !ok);
    const explanation = {
      OPTIMAL:"在当前范围与约束下已证明目标最优。",
      FEASIBLE:"已找到可行方案，尚未证明最优。",
      INFEASIBLE:"请检查停用条件和锁定课次，或扩大允许调整的时间范围。教师、分班和固定活动仍保持不变。",
      UNKNOWN:"本次计算未能确定结果，可以缩小停用清单后重试。"
    };
    const contrast = ok && direct?.status === "INFEASIBLE" ?
      "只改直接受影响的课次无解，允许其他课次配合后可行。" : "";
    el("repair-summary").textContent = contrast + (explanation[report.status] || "请检查计算记录。");
    el("allow-week").hidden = report.status !== "INFEASIBLE" || el("repair-scope").value !== "day" || days < 2;
    el("comparisons").replaceChildren(comparison("只改受影响课次", direct, false), comparison("允许联动调整", report, true));
    const blockers = el("blockers");
    blockers.replaceChildren();
    for (const [label, result] of [["联动调整", report], ["只改受影响课次", direct]]) {
      if (!result?.conflicts?.length) continue;
      const details = node("details");
      details.open = !ok && result === report;
      details.append(node("summary", label + " · " + result.conflicts.length + " 条冲突提示"));
      const list = node("ul");
      for (const problem of result.conflicts) list.append(node("li", problem));
      details.append(list);
      blockers.append(details);
    }
    el("repair-output").hidden = !ok;
    el("change-list").replaceChildren();
    if (ok) {
      const changes = report.changes;
      const n = changes.filter(c => c.direct).length;
      el("change-count").textContent = "直接影响 " + n + " · 配合调整 " + (changes.length - n);
      if (!changes.length) el("change-list").append(node("p", "停用时段未与现有课次冲突。"));
      for (const change of changes) el("change-list").append(changeRow(change));
      el("repair-actions").querySelectorAll("input[name=ticket],button").forEach(control => {
        if (control.name === "ticket") control.value = ticket || "";
        control.disabled = !ticket;
      });
    }
    el("repair-result").hidden = false;
  }

  function announce(text, className) {
    el("repair-status").replaceChildren(node("p", text, className));
  }

  async function preview() {
    clearPreview();
    if (!outages.size) return;
    const controller = new AbortController();
    pending = controller;
    el("repair-preview").disabled = true;
    el("repair-result").setAttribute("aria-busy", "true");
    announce("正在比较两种调整方式并独立复核课表…", "rp-pending");
    const form = el("repair-form");
    const data = new FormData(form);
    data.set("outages", JSON.stringify([...outages.values()]));
    data.set("frozen", JSON.stringify([...frozen].filter(id=>!inherited.has(id))));
    data.set("scope", el("repair-scope").value);
    data.set("earliest", el("repair-earliest").value);
    el("repair-status").scrollIntoView({block:"nearest"});
    try {
      const response = await fetch(form.action, {method:"POST", body:data, signal:controller.signal});
      const result = await response.json();
      if (controller !== pending) return;
      if (!response.ok || result.error) {
        announce(result.error || "未能完成计算，请核对停用条件。", "warn");
        return;
      }
      showResult(result);
      el("repair-status").replaceChildren();
      el("repair-result").focus({preventScroll:true});
      el("repair-result").scrollIntoView({block:"nearest"});
    } catch (error) {
      if (controller !== pending) return;
      announce("未能读取试排结果。请确认本机服务已运行，刷新页面后重试。", "warn");
    } finally {
      if (controller === pending) {
        el("repair-result").removeAttribute("aria-busy");
        el("repair-preview").disabled = false;
        pending = null;
      }
    }
  }

  const numbers = n => Array.from({length:n}, (_,i) => i + 1);
  setOptions("outage-day", numbers(days), dayName);
  setOptions("repair-earliest", Array.from({length:days*periods-earliest},(_,i)=>i+earliest),
    t => t===0 ? "周初 · 全周尚未开始" : dayName(weekday(t))+" 第 "+periodNo(t)+" 节起");
  el("repair-earliest").onchange = refresh;
  setOptions("outage-from", numbers(periods));
  setOptions("outage-to", numbers(periods));
  setOptions("repair-lesson", timetable, lessonName, l => l.id);
  const first = timetable.find(l => l.duration === 1 && l.size > 6) || timetable[0];
  if (first) el("repair-lesson").value = first.id;
  el("outage-kind").onchange = resources;
  el("outage-from").onchange = () => {
    if (+el("outage-to").value < +el("outage-from").value) el("outage-to").value = el("outage-from").value;
  };
  el("outage-to").onchange = () => {
    if (+el("outage-from").value > +el("outage-to").value) el("outage-from").value = el("outage-to").value;
  };
  el("outage-form").addEventListener("change", clearPreview);
  el("outage-form").onsubmit = event => {
    event.preventDefault();
    const day = +el("outage-day").value, start = +el("outage-from").value;
    for (let p = start; p <= +el("outage-to").value; p++) {
      addOutage(el("outage-kind").value, el("outage-resource").value, slotKey(day,p));
    }
    selected = slotKey(day,start);
    refresh();
  };
  el("clear-outages").onclick = () => { outages.clear(); refresh(); };
  el("lock-add").onclick = () => toggleLock(el("lock-lesson").value);
  el("repair-scope").onchange = refresh;
  el("allow-week").onclick = () => {
    el("repair-scope").value = "week";
    refresh();
    preview();
  };
  el("repair-lesson").onchange = () => { clearPreview(); chooseLesson(); };
  el("repair-room-example").onclick = () => example("room");
  el("repair-teacher-example").onclick = () => example("teacher");
  el("repair-form").onsubmit = event => { event.preventDefault(); preview(); };
  const source = el("repair-run");
  if (source) {
    const original = source.value;
    source.addEventListener("change", () => {
      clearPreview();
      const changed = source.value !== original;
      document.querySelector(".rp-quick").hidden = changed;
      el("rp-layout").hidden = changed;
      if (changed) source.form.querySelector("button").focus();
    });
  }
  resources();
  refresh();
  chooseLesson();
})();
