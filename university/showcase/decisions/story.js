"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const all = selector => Array.from(document.querySelectorAll(selector));
  const source = JSON.parse($("records").textContent);
  const {berkeley: b, austin: a, irvine: u} = source;
  const fmt = new Intl.NumberFormat("en-US");
  const n = value => value == null ? "—" : fmt.format(value);
  const time = m => [Math.floor(m / 60), m % 60].map(x => ("0" + x).slice(-2)).join(":");
  const signed = value => value > 0 ? "+" + n(value) : n(value);
  const text = (id, value) => { $(id).textContent = value; };
  const html = (id, value) => { $(id).innerHTML = value; };
  const options = (id, entries) => {
    $(id).replaceChildren(...entries.map(([key, label]) => new Option(label, key)));
  };
  const listen = (id, handler, event="change") => $(id).addEventListener(event, handler);
  const click = (id, fn) => listen(id, fn, "click");
  const radio = name => document.querySelector('input[name="' + name + '"]:checked').value;
  const choose = (name, value) => {
    document.querySelector('input[name="' + name + '"][value="' + value + '"]').checked = true;
  };
  const watch = (name, fn) => all('input[name="' + name + '"]').forEach(e => e.addEventListener("change", fn));
  const stats = entries => '<dl class="numbers">' + entries.map(([term, value]) =>
    "<div><dt>" + term + "</dt><dd>" + value + "</dd></div>").join("") + "</dl>";
  const fact = (v, unit) => '<p class="big">' + v + '<span>' + unit + '</span></p>';
  const category = (label, tone="green") => '<div class="kicker ' + tone + '">' + label + "</div>";
  const legend = entries => entries.map(([cl, name, count]) =>
    '<span><i class="' + cl + '"></i>' + name + ' <strong>' + n(count) + "</strong></span>").join("");
  const dots = entries => entries.map(([cl, name, count]) => ('<i class="' + cl + '"></i>').repeat(count)).join("");
  const archives = {};
  const put = (type, detail) => {
    const {formal, evidence_type, term} = source[type];
    archives[type] = {case: type, term, evidence_type, university_wide: formal, ...detail};
  };

  // The first reason is an ordered classification. A calendar can have multiple conflicts.
  const outcomes = {
    room_overlap: ["Room overlap", "orange"],
    teaching_conflict: ["Transfer too short", "gold"],
    outside_eligibility_unknown: ["Approval unknown", "gray"],
    membership_shortfall: ["Protected places lost", "purple"],
    conditional_only: ["Retained conditionally", "green"]
  };
  const clocks = [1020, 1110, 1200];
  const elevations = all(".station svg").map(s => s.cloneNode(true));
  const mode = {fixed: "Fixed", personal: "Personal", edge_guard: "Edge guard"};
  const policy = {isolate: "isolate disputed rooms", lower_reported: "use lower limits"};
  const name = r => r.days === "room"
    ? r.code === "to_evans_648" ? "100A to Evans" : "375 to Wheeler"
    : (r.days === "MW" ? "Mon + Wed" : "Wed") + " · " + time(r.a) + " / " + time(r.m);
  const parent = () => b.parents.find(r => r.id === Number($("parent").value));
  const base = p => "MW-1020-" + p.control;
  const pick = code => parent().trials.find(r => r.code === code);
  const setButton = (id, active) => $(id).setAttribute("aria-pressed", String(active));
  let current;
  options("parent", b.parents.map(p => [p.id, "#" + p.id + " · " + mode[p.mode] + " · " + p.paired +
    "% pairing · " + (p.policy === "isolate" ? "Isolated" : "Lower") + " · " +
    (p.earlier === "posted" ? "Posted" : "Mon 15:00") + " · 140 " + time(p.control)]));
  html("lecture", ["100A", "140"].map((subject, i) =>
    '<fieldset class="grid3"><legend class="sr">Wednesday ECON ' + subject +
    ' start</legend><strong aria-hidden="true">' + subject + '</strong>' +
    clocks.map(m => '<label><input type="radio" name="clock' + i + '" value="' + m +
      '" aria-describedby="clock-hint"><span><span class="sr">' + time(m) +
      '</span><b aria-hidden="true">' + subject + '</b></span></label>').join("") + '</fieldset>').join(""));

  function verdict(p, r) {
    const [label, tone] = outcomes[r.state];
    const common = [
      ["Room overlaps", r.rooms],
      ["Failed transfers", r.transfers],
      ["Teaching labels ending later", r.staff_later],
      ["Added long staff breaks", signed(r.staff_long_gap_change)]
    ];
    let top, explanation, extra = "", entries;
    if (r.state === "room_overlap") {
      top = fact(n(r.rooms), "room conflicts");
      explanation = r.days === "room"
        ? "A conservative Monday hold for ECON 271 blocks Evans 648. Its capacity is also unknown."
        : "ECON 100A and 140 would both book Wheeler 150 at " + time(r.a) + "." +
          (r.transfers ? " The transfer would fail on Wednesdays too." : "");
      entries = common.slice(1);
    } else if (r.state === "teaching_conflict") {
      top = fact(n(r.transfers), "failed transfers");
      explanation = "Teaching begins " + (15-r.gap) + " minutes too soon every Wednesday. " +
        "The repeated teaching label is provisional. Travel time is an assumption.";
      entries = [common[0], ...common.slice(2)];
    } else if (r.state === "outside_eligibility_unknown") {
      top = fact("24", "registrants to check");
      explanation = "Moving ECON 375 removes the crossing. Its registrants’ other commitments, accessibility and permission to move remain unknown.";
      entries = [common[0], ["Building change", "None"], ["Approval", "Unknown"]];
    } else if (r.state === "membership_shortfall") {
      top = fact(n(r.match.deficit), "protected places short");
      explanation = "The instructor could make the trip, but only " + n(r.match.matched) + " of " +
        n(r.match.required) + " protected ECON 140 memberships could be matched.";
      entries = [["Without any permitted option", n(r.match.no_option)], ...common.slice(2)];
      if (r.earlier_veto) extra = " Earlier exclusion #" + r.earlier_veto + " is retained.";
    } else {
      top = fact(n(r.conditional), "keep full schedules");
      explanation = "All earlier recipients keep their places. The " + n(p.N-p.before) +
        " already without schedules still wait. No discussion assignments change.";
      entries = [["Students finishing later", n(r.student.students_later)],
        ["Students with more long breaks", n(r.student.students_more_long_gaps)],
        ...common.slice(2)];
      extra = " " + r.student.groups_below + " request groups still fall below 95%.";
    }
    const bottom = r.student ? "Long breaks last at least 90 minutes." :
      "Student outcome unavailable. A blocked plan has no completion score.";
    html("b-result", category(label, tone) + top + "<p>" + explanation + "</p>" + stats(entries) +
      '<p class="minor">' + bottom + extra + "</p>");
  }

  function selectTrial(code, keepDay=false) {
    const p = parent();
    // The unchanged W and MW clocks are identical. Only MW is stored.
    const r = pick(code) || (code === "W-1020-" + p.control ? pick(base(p)) : null);
    current = r.code;
    if (!keepDay) choose("day", r.days === "room" ? "MW" : code === base(p) ? "W" : r.days);
    choose("clock0", r.a);
    choose("clock1", r.m);
    const moved = r.days === "room";
    const place = moved ? r.code === "to_evans_648" ? "Evans 648" : "Wheeler 150" : null;
    all(".station svg").forEach((s,i) => {
      const icon = moved ? (r.code === "to_evans_648" ? 0 : 1) : i;
      s.replaceWith(elevations[icon].cloneNode(true));
    });
    text("from", place || "Evans 648");
    text("to", place || "Wheeler 150");
    text("elapsed", r.gap + " min");
    text("need", moved ? "Same room" : "15 min required");
    text("arrival", "100A starts " + time(r.a + 10));
    text("clock-hint", (moved ? "The room move applies to both days. Picking a time restores the original rooms. " :
      radio("day") === "W" ? "Monday stays at 17:00 / " + time(p.control) + ". " : "Both days use these starts. ") +
      "Select a 90-minute booking. Teaching starts 10 minutes later.");
    document.querySelector(".route").classList.toggle("short", r.transfers > 0);
    $("lecture").classList.toggle("collision", !!r.rooms && !moved);
    verdict(p, r);
    setButton("original", !moved && current === base(p));
    setButton("late", r.code === "W-1200-1110");
    setButton("swap", r.code === "MW-" + p.control + "-1020");
    setButton("evans", r.code === "to_evans_648");
    setButton("wheeler", r.code === "to_wheeler_150");
    all("#ledger button").forEach(el => el.setAttribute("aria-pressed", String(el.dataset.code === current)));
    const {trials, ...plan} = p;
    put("berkeley", {starting_plan: plan, reference: pick(base(p)), trial: r, permissions: b.permissions,
      note: "Fall simulation with protected incumbents. Conditional counts describe simulated people. All clock values in minutes after midnight."});
  }
  function resetPlan() {
    const p = parent();
    text("starting", n(p.before) + " of " + n(p.N) + " complete before the transfer check. The 95% line is " + n(p.target) + ".");
    text("ledger-title", "Plan #" + p.id + " · All " + p.trials.length + " alternatives");
    text("ledger-note", "This plan uses " + p.paired + "% pairing and the " + mode[p.mode].toLowerCase() +
      " policy. We " + policy[p.policy] + " and " +
      (p.earlier === "posted" ? "keep the posted ECON 101A time." : "move Monday’s ECON 101A to 15:00.") +
      " Start times are shown for 100A / 140. Select a row to inspect it. Dashes indicate unscored outcomes.");
    html("ledger", '<div class="thead"><span>Day · starts or room move</span><span>First finding</span>' +
      '<span>Retained</span><span>Later finish</span><span>More breaks</span></div>' +
      p.trials.map(r => '<button data-code="' + r.code + '"><span>' + name(r) + '</span><span class="' +
        outcomes[r.state][1] + '">' + outcomes[r.state][0] + '</span>' +
        [["Retained", r.conditional], ["Later finish", r.student?.students_later],
          ["More breaks", r.student?.students_more_long_gaps]].map(([k,v]) =>
          '<span><small>' + k + ' </small>' + n(v) + '</span>').join("") + '</button>').join(""));
    all("#ledger button").forEach(el => {
      const r = pick(el.dataset.code);
      const impact = r.student ? n(r.conditional) + " retained. " + n(r.student.students_later) +
        " finish later. " + n(r.student.students_more_long_gaps) + " have more long breaks." :
        "Student outcome unavailable.";
      el.setAttribute("aria-label", name(r) + ". " + outcomes[r.state][0] + ". " + impact);
    });
    selectTrial(base(p));
  }
  const showTrial = code => {
    selectTrial(code);
    $("parent").focus({preventScroll:true});
    $("parent").closest(".tools").scrollIntoView({block:"start"});
  };
  listen("ledger", e => {
    const el = e.target.closest("button");
    if (el) showTrial(el.dataset.code);
  }, "click");
  listen("parent", resetPlan);
  ["day", "clock0", "clock1"].forEach(k => watch(k, () =>
    selectTrial([radio("day"), radio("clock0"), radio("clock1")].join("-"), true)));
  click("original", () => selectTrial(base(parent())));
  click("late", () => selectTrial("W-1200-1110"));
  click("swap", () => selectTrial("MW-" + parent().control + "-1020"));
  click("evans", () => selectTrial("to_evans_648"));
  click("wheeler", () => selectTrial("to_wheeler_150"));
  const attempts = b.parents.flatMap(p => p.trials);
  const both = attempts.filter(t => t.rooms && t.transfers).length;
  text("b-summary", "Only " + b.with_option + " of " + b.parents.length +
    " starting plans have a conditional way to keep everyone previously served. All such moves produce 13 new long staff breaks.");
  const outcomesList = Object.entries(outcomes).map(([id, [label, cl]]) => [cl, label, b.states[id]]);
  html("b-chart", '<div class="stack" aria-hidden="true">' + outcomesList.map(([cl, label, value]) =>
    '<i class="' + cl + '" style="flex:' + value + '"></i>').join("") +
    '</div><div class="categories">' + legend(outcomesList) + '</div><p class="minor">All ' + n(b.count) +
    ' proposals are counted by first finding. ' + both + ' room conflicts also fail the transfer. ' +
    attempts.filter(t => t.earlier_veto).length + ' earlier time exclusions remain linked to their exchange trials. No permissions have been established.</p>');
  function resetB() {
    $("parent").value = 222;
    resetPlan();
  }

  const controls = ["edition", "rotation", "walk", "N", "q"];
  const words = {print: "Print", direct: "Direct", index: "Index", syllabus: "Syllabus",
    calendar_week: "Calendar week", meeting_index: "Meeting index"};
  controls.forEach(k => {
    const values = Array.from(new Set(a.cells.map(v => v[k])));
    options(k, values.map(v => [v, words[v] || (v + (k === "walk" ? " min" : ""))]));
  });
  const reasons = {p92_unresolved: "Unresolved exam", p95_ticket: "Event attendance",
    p95_review: "Event review", p97_calendar: "Calendar change", p98_change: "Section exception"};
  const stageText = {
    freeze: "Hold every affected route for review. Leave all unaffected registrations in place.",
    ugs: "Change only the signature course. Keep the first five slots fixed for each affected applicant.",
    reselect: "Reconsider all six slots for each affected applicant. Keep earlier workload limits and leave unaffected schedules untouched.",
    residual: "Lock all returning applicants in place. Offer the remaining options to those who had no complete schedule."
  };
  const workNames = ["Breaks ≥ 90 min", "Missed lunches", "Longest stretch (min)", "Minutes outside 09–17",
    "Building changes", "Class days", "Peak day (min)", "Adjacent long classes"];
  let selected;
  function eventTest() {
    const c = a.cells[selected];
    const {demand, trials, quota} = c.ticket;
    const [supply, matched] = trials.find(v => v[0] === Number($("quota").value));
    text("ticket-result", !demand ? "No mandatory event requests in this sample. A supply threshold is undefined." :
      n(matched) + " of " + n(demand) + " applicants fit by clock alone. All would fit at " +
      quota + " tickets per event. None meets every personal limit. Attendance adds at least 60 minutes outside 09:00–17:00. No seats are issued in this test.");
    put("austin", {sample: selected+1, cohort: c, selected_stage: radio("stage"), tested_quota: supply,
      matched_by_time_only: matched, workload_metrics: a.metrics, real_seats: a.real_seats,
      verified_staff: a.verified_staff, note: "Simulation. Work sums follow only recovered positions at stages 3–4. First service never counts as recovery. Ticket sensitivity is separate."});
  }
  function drawStage() {
    const c = a.cells[selected], stage = radio("stage");
    const s = c.stages[stage];
    const stable = c.before-c.affected;
    const unseen = c.N-c.before-s.first;
    const groups = [["stable", "Unaffected", stable], ["again", "Recovered", s.recovered],
      ["waiting", "Still on hold", s.pending], ["first", "First service", s.first],
      ["none", "Never served", unseen]];
    text("a-sample", "Sample " + (selected+1) + " / " + a.cells.length);
    $("dots").style.setProperty("--columns", c.N === 120 ? 20 : 12);
    html("dots", dots(groups));
    html("a-legend", legend(groups));
    text("stage-hint", stageText[stage]);
    const cost = s.recovered ? (s.recovered === 1 ? " The returning applicant has" :
      " All " + n(s.recovered) + " recovered applicants have") +
      " more long breaks than in the original plan." : "";
    const stageNo = Object.keys(stageText).indexOf(stage)+1;
    html("a-result", category("Stage " + stageNo + " of 4") + fact(n(s.complete) + " / " + n(c.N), "complete") +
      "<p>" + n(c.before) + " had complete schedules. Of the " + n(c.affected) +
      " affected, " + n(s.recovered) + (s.recovered === 1 ? " regains" : " regain") +
      " a full plan and " + n(s.pending) + (s.pending === 1 ? " stays" : " stay") + " on hold." + cost + "</p>" +
      stats([["First schedules", n(s.first)], ["Returning registrations switched", n(s.switches)],
        ["Teaching periods moved", "0"], ["Unconfirmed final times", n(s.missing_finals)]]) +
      '<p class="minor">Each of three shared CS pools has a hypothetical quota of ' + c.q +
      '. Real seats and instructor workloads remain unknown.</p>');
    const labels = ["Measure", "Original", "Pre-hold", "Repaired", "Worse than original"];
    html("work", !s.recovered ? '<p class="empty">No recovered applicants at this stage. Their matched workload measures are unavailable.</p>' :
      '<p class="minor">Sums for ' + (s.recovered===1 ? "the one returning applicant" : "the same " + s.recovered + " returning applicants") +
      '. The last column counts people. A smaller value is preferable for each measure.</p><table><caption class="sr">Matched workload totals of recovered positions</caption>' +
      '<thead><tr>' + labels.map(v => '<th scope="col">' + v + '</th>').join("") +
      '</tr></thead><tbody>' + c.work.map((r,j) => '<tr><th scope="row">' + workNames[j] + '</th>' +
        [r.first, r.before, r.after, r.worse].map((v,i) => '<td data-label="' + labels[i+1] +
          '" class="' + (i===3 && v ? 'orange' : '') + '">' + n(v) + '</td>').join("") + '</tr>').join("") +
      '</tbody></table><p class="minor">The original plan used v1. The pre-hold plan used v1b. A missed lunch means fewer than 30 consecutive free minutes between 11:30 and 14:00. Adjacent long classes each last at least 75 minutes and have less than 20 minutes between them.</p>');
    text("reasons", "Reasons overlap. The figures count recovered / affected applicants under each reason. A hold signals uncertainty.");
    html("flags", stats(Object.entries(reasons).map(([id,label]) => [label, (s.resolved[id] || 0) + " / " + (c.flags[id] || 0)])) +
      '<p class="minor">With all six slots open for repair, ' + c.empty + (c.empty === 1 ? ' has' : ' have') + ' no permitted route and the shared pools exclude ' +
      (c.bound.excluded-c.empty) + ' more. Up to ' + c.first_limit + ' first schedules could fit by remaining capacity alone. ' +
      (c.mobility.arithmetic_spare ? "A later check of all protected moves finds only " +
        c.mobility.additional_bound + " additional placements possible. The two existing groups use all " +
        c.mobility.stock + " units across three shared limits." : "Stage 4 reaches that bound.") + '</p>');
    eventTest();
  }
  function drawA() {
    selected = a.cells.findIndex(c => controls.every(k => String(c[k]) === $(k).value));
    const t = a.cells[selected].ticket;
    $("tickets").hidden = !t.demand;
    options("quota", t.trials.map(([q]) => [q, q + (q===t.quota ? " · clock threshold" : "")]));
    $("quota").value = t.quota ?? 0;
    drawStage();
  }
  controls.forEach(k => listen(k, drawA));
  watch("stage", drawStage);
  listen("quota", eventTest);
  const t = a.totals;
  html("a-summary", '<div>' + fact(n(t.recovered), 'recovered') + '<p>Of ' + n(t.before) + ' previously complete positions, ' +
    n(t.affected) + ' went on hold. Of those, ' + n(t.empty) + ' lack a permitted route and ' +
    n(t.pending-t.empty) + ' more cannot fit in the shared pools. All ' + n(t.worse) +
    ' who return have more long breaks than in v1.</p></div><div>' + fact(n(t.first), 'first schedules') +
    '<p>Another ' + n(t.N-t.before) + ' positions had no schedule before the holds. The last stage reaches its first-service ceiling in ' +
    t.tight + ' samples. A later check traced ' + n(t.first_limit-t.first) +
    ' apparent vacancies to three shared limits. Even allowing every protected recipient to move adds no one.</p></div>');
  function resetA() {
    controls.forEach((k,i) => { $(k).value = ["syllabus", "calendar_week", 10, 120, 16][i]; });
    choose("stage", "residual");
    drawA();
  }

  const dateLabels = ["Feb 14", "Feb 21", "Feb 28", "May 2"];
  $("dates").insertAdjacentHTML("beforeend", u.dates.map((d,i) =>
    '<label><input type="radio" name="date" value="' + d.date + '"><span>' + dateLabels[i] + '</span></label>').join(""));
  const snapshot = () => u.dates.find(d => d.date === radio("date"));
  function recordU() {
    const x = Number($("newcomers").value);
    put("irvine", {snapshot: snapshot(), method: radio("count"), authorized_capacity: null,
      seminar: {date: "2014-02-28", sample: u.feb, assumed_new_in_open_sections: x,
        continuing_conditional: u.lo+x, interval: [u.lo,u.hi]},
      note: "Printed limits from reciprocal groups with equal maxima only. The seminar calculation is a separate February sensitivity. No authorization to offer places."});
  }
  function drawDate() {
    const d = snapshot();
    const many = d.aligned_repeated_sum, once = d.aligned_once_sum;
    const repeat = radio("count") === "repeated";
    text("u-context", n(d.codes) + " printed codes · " + n(d.ug) + " undergraduate academic codes");
    text("cluster", d.aligned_max + " groups with equal limits");
    html("bars", [["Per code", many, repeat], ["Per group", once, !repeat]].map(([label,value,active]) =>
      '<div class="bar ' + (active ? "selected" : "") + '"><div class="row"><span>' + label +
      '</span><strong>' + n(value) + '</strong></div><div class="track"><i style="width:' +
      (100*value/many) + '%"></i></div></div>').join(""));
    text("u-hint", d.closed + " groups have complete reciprocal notices. " + d.mismatch +
      (d.mismatch === 1 ? " disagrees on the limit and stays" : " disagree on the limit and stay") +
      " outside this comparison. Component and combined enrollment counts disagree in " + d.residual + " groups.");
    html("u-result", category(repeat ? "Repeated limits" : "Shared limits", repeat ? "orange" : "green") +
      fact(n(repeat ? many : once), "sum of maxima") +
      "<p>Counting each limit at every code adds " + n(many-once) +
      " to the sum. Neither method identifies available seats.</p>" +
      stats([["Requests", n(d.requests)], ["Section enrollments", n(d.own)],
        ["Codes with fewer requests", n(d.below)], ["Waitlist entries", n(d.wl_sum)]]) +
      '<p class="minor">All undergraduate academic codes above. ' +
      (d.wl_sum === null ? "Waitlist values are unavailable for this date." :
        n(d.queue_visible) + " numeric waitlists, " + n(d.queue_off) + " off, " + n(d.queue_na) + " unavailable.") +
      " Counts can repeat the same person.</p>");
    recordU();
  }
  function drawReserve() {
    const x = Number($("newcomers").value);
    const groups = [["stable", "Enrolled", u.hi-u.lo], ["reserve", "Still reserved", u.hi-x],
      ["again", "Potentially available", u.lo+x]];
    html("open", dots(groups));
    html("seat-legend", legend(groups));
    text("new-value", n(x));
    html("reserve-result", category("Conditional · " + u.lo + "–" + u.hi) +
      fact(n(u.lo+x), "continuing students") +
      "<p>If " + x + " of the 54 enrolled in open sections are new, the remaining reserve is " +
      (u.hi-x) + ". Every open section has at most eight enrolled, below its reserve of ten.</p>" +
      stats([["Printed in nine open sections", "180"], ["Already enrolled", "−54"],
        ["Reserve still required", "−" + (u.hi-x)], ["Additional continuing places", n(u.lo+x)]]) +
      '<p class="minor">Each mark represents one place pooled across nine sections. The actual enrollment mix is unknown. This model assumes no other restriction.</p>');
    recordU();
  }
  const {feb, may} = u;
  html("seminar", "<p><strong>Why not " + (feb.max_sum-feb.enrollments) + "?</strong> Of " + feb.max_sum +
    " printed places, " + feb.enrollments + " were occupied. The three new-only sections account for 30 of the remaining places. Continuing students cannot take those. The other nine sections still have reserves.</p>" +
    "<p><strong>May 2 is a separate observation.</strong> The same twelve listings show " + may.enrollments + " enrollments against " + may.max_sum +
    " printed places. " + may.above_max + " sections exceed their printed maxima. The cause is unknown. We do not apply February’s rule to May.</p>");
  function resetU() {
    choose("date", u.dates.at(-1).date);
    choose("count", "once");
    $("newcomers").value = 0;
    drawDate();
    drawReserve();
  }
  watch("date", drawDate);
  watch("count", drawDate);
  listen("newcomers", drawReserve, "input");

  const resets = {berkeley: resetB, austin: resetA, irvine: resetU};
  const order = Object.keys(resets);
  let active;
  for (const key of order) {
    resets[key]();
    $(key).querySelector("[data-reset]").addEventListener("click", resets[key]);
  }
  all(".refs a").forEach(el => { el.target = "_blank"; el.rel = "noopener noreferrer"; });
  document.querySelector("footer").hidden = false;
  click("download", () => {
    const item = {...archives[active], source_payload_sha256: source.releases};
    const url = URL.createObjectURL(new Blob([JSON.stringify(item,null,2) + "\n"], {type:"application/json"}));
    const a = document.createElement("a");
    a.href = url;
    a.download = "wfla-" + active + "-comparison.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  });
  function view() {
    const target = location.hash.slice(1);
    if (active && target === "story") {
      $("story").focus();
      return;
    }
    active = order.includes(target) ? target : "berkeley";
    const next = order[(order.indexOf(active)+1) % order.length];
    all("nav a").forEach((el,i) => {
      const key = order[i];
      $(key).hidden = key !== active;
      if (key === active) el.setAttribute("aria-current", "page");
      else el.removeAttribute("aria-current");
      if (key === next) {
        $("next").href = el.hash;
        $("next").textContent = "Next · " + key[0].toUpperCase() + key.slice(1) + " →";
      }
    });
    document.title = $(active).querySelector("h1").textContent + " · WFLA Scheduling lab";
    window.scrollTo(0, 0);
  }
  window.addEventListener("hashchange", () => {
    view();
    if (location.hash !== "#story") $("story").focus({preventScroll:true});
  });
  view();
})();
