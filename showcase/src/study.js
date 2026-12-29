'use strict'
;(() => {
  const byId = id => document.getElementById(id)
  const {example, matrix, links, totals, scope} = JSON.parse(byId('evidence').textContent)
  const number = v => Number.isInteger(v) ? v.toLocaleString('en-US') : 'Unknown'
  function pct(n, d) {
    if (!d) return 'Not applicable'
    const value = 100 * n / d
    // A result just under 95% must never display as 95.0%.
    const near = 100 * n !== 95 * d && value.toFixed(1) === '95.0'
    return value.toFixed(near ? 3 : 1) + '%'
  }
  const reaches = (n, d, goal = 95) => d > 0 && 100 * n >= goal * d
  const choose = (id, nodes) => byId(id).replaceChildren(...nodes)
  const label = (id, value) => { byId(id).textContent = value }
  const put = (name, words, css) => {
    const node = document.createElement(name)
    if (words != null) node.textContent = words
    if (css) node.className = css
    return node
  }
  const anchor = (href, words) => {
    const a = put('a', words)
    a.href = href
    a.target = '_blank'
    a.rel = 'noopener noreferrer'
    return a
  }
  const noun = (n, one, many = one + 's') => number(n) + ' ' + (n === 1 ? one : many)
  const chooseList = (key, values, view) => {
    choose(key, values.map(v => new Option(view ? view(v) : v, v)))
  }
  const selectButton = (list, active) => {
    list.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b === active)))
  }

  // The illustration uses only the dates explicitly present in the archived week.
  const clock = v => String(Math.floor(v / 60)).padStart(2, '0') + ':' + String(v % 60).padStart(2, '0')
  const dates = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri']
  const first = 11 * 60, end = 16 * 60, duration = end - first
  const dayIndex = iso => new Date(iso + 'T00:00:00Z').getUTCDay() - 1
  const messages = {
    before: 'The original Thursday discussion is canceled before the term starts.',
    compact: 'Monday now has both the lecture and discussion. Thursday is free of this course.',
    spread: 'The discussion stays on Thursday, one hour later. No day has more than 50 minutes of this course.'
  }
  function showWeek(key) {
    const plan = example.variants[key]
    selectButton(byId('week-switch'), document.querySelector('[data-week="' + key + '"]'))
    const head = put('div', null, 'day-head')
    head.append(put('span'), ...dates.map(d => put('span', d)))
    const grid = put('div', null, 'week-grid')
    grid.setAttribute('aria-hidden', 'true')
    for (let time = first; time <= end; time += 60) {
      const line = put('div', null, time === end ? 'grid-row end' : 'grid-row')
      line.append(put('span', clock(time)), ...dates.map(() => put('div')))
      grid.append(line)
    }
    const blocks = put('div', null, 'week-blocks')
    const entries = []
    const original = example.when[1]
    const shown = plan.sections.slice()
    if (!shown.includes(original)) shown.push(original)
    for (const id of shown) {
      const meeting = example.courses[id]
      const lecture = meeting.kind === 'LEC'
      const cut = id === original && key !== 'before'
      const kind = cut ? 'Canceled' : lecture ? 'Lecture' : 'Discussion'
      const stamp = clock(meeting.instruction) + '–' + clock(meeting.end)
      const weekday = meeting.week.map(iso => dates[dayIndex(iso)]).join(', ')
      const line = put('li')
      line.append(anchor(meeting.source, kind + ' ' + meeting.section),
        ' · ' + weekday + ' ' + stamp + ' · ' + meeting.room)
      entries.push(line)
      for (const iso of meeting.week) {
        const block = put('span', null, 'meeting' + (cut ? ' removed' : lecture ? '' : ' dis'))
        block.style.setProperty('--day', dayIndex(iso))
        block.style.setProperty('--time', (meeting.instruction - first) * 100 / duration + '%')
        block.style.setProperty('--duration', (meeting.end - meeting.instruction) * 100 / duration + '%')
        block.title = kind + ' ' + meeting.section + ' · ' + stamp + ' · ' + meeting.room
        const name = put('span')
        name.append(put('span', kind, 'long'), put('span', cut ? 'Off' : lecture ? 'Lec' : 'Disc', 'short'))
        const start = put('time', clock(meeting.instruction))
        start.dateTime = iso + 'T' + clock(meeting.instruction)
        block.append(name, start)
        blocks.append(block)
      }
    }
    grid.append(blocks)
    choose('timetable', [head, grid])
    choose('meetings', entries)
    label('peak', number(plan.peak))
    label('days', number(plan.days))
    label('week-annotation', messages[key])
  }
  byId('week-switch').addEventListener('click', e => {
    const key = e.target.closest('button')?.dataset.week
    if (key) showWeek(key)
  })

  // This is a read-only projection of the checked records. No interpolation.
  const unique = field => [...new Set(matrix.panels.map(p => p[field]))]
  const classroomLabels = {isolate: 'Exclude two', lower_reported: 'Lower capacity'}
  const sections = matrix.sections.slice().sort((a, b) =>
    a.course.localeCompare(b.course, 'en', {numeric:true}) || a.section.localeCompare(b.section, 'en', {numeric:true}))
  const codes = Object.fromEntries(matrix.sections.map((s, i) => [s.id, i]))
  choose('class', sections.map(s => new Option(s.course + ' · ' + s.section + ' / ' + s.id, s.id)))
  chooseList('walk', unique('walk'), n => n + ' min')
  chooseList('overlap', unique('share'), n => n + '%')
  chooseList('rooms', unique('room'), id => classroomLabels[id])
  const capText = {
    no_exposure: 'No previously complete student was assigned to this discussion.',
    seat_shortfall: 'Even before checking travel and timing, the remaining seats are insufficient for 95% recovery.',
    timing_or_walk: 'Timing or travel conflicts prevent 95% recovery even when other students can move.',
    not_proven_below: 'The seat and timing bounds do not rule out 95% recovery.',
    linked_demand: 'Linked course requirements prevent 95% recovery.'
  }
  const fields = ['Strategy', 'Restored', 'Others moved', 'Extra seats', 'Complete schedules']
  function displayRate(n, d, goal) {
    const box = put('td')
    if (d === 0) {
      box.textContent = 'Not applicable'
    } else {
      const span = put('span', pct(n,d), 'rate ' + (reaches(n,d,goal) ? 'reached' : 'missed'))
      box.append(put('strong', number(n) + ' / ' + number(d)), span)
    }
    return box
  }
  function rowFor(result, cohort) {
    const tr = put('tr', null, result.kind)
    const name = put('th', result.label)
    name.scope = 'row'
    tr.append(name, displayRate(result.restored, cohort.affected, result.target),
      put('td', number(result.moved)), put('td', number(result.extra)), displayRate(result.complete, cohort.n, 95))
    Array.from(tr.children).forEach((c,i) => { c.dataset.label = fields[i] })
    return tr
  }
  let current
  function renderRecord() {
    const classId = byId('class').value, target = Number(byId('goal').value)
    const panel = matrix.panels.find(p => p.walk === Number(byId('walk').value) &&
      p.share === Number(byId('overlap').value) && p.room === byId('rooms').value)
    const classIndex = codes[classId]
    const section = matrix.sections[classIndex]
    const row = Object.fromEntries(matrix.headers.map((field, j) => [field, panel.rows[classIndex][j]]))
    const prefix = section.course + ' · Discussion ' + section.section
    const affected = row.affected
    const remaining = panel.complete - affected
    const restored = row['r' + target], extra = row['extra' + target]
    const goal = Math.ceil(affected * target / 100)
    const plans = [
      {kind: 'off', label:'No repair', restored:0, moved:0, extra:0, complete:remaining, below:row.withdrawn_low},
      {kind:'local', label:'Reassign affected only', restored:row.local, moved:0, extra:0,
       complete:remaining + row.local, below:row.local_low},
      {kind:'global', label:'Allow others to move', restored:row.global, moved:row.moved, extra:0,
       complete:remaining + row.global + row.new, below:row.global_low},
      {kind:'paid', label:'Allow extra seats', restored, moved:0, extra, target,
       complete:remaining + restored, below:row['low' + target]}
    ]
    const cohort = {n:panel.n, affected, completeBefore:panel.complete, newlyComplete:row.new}
    const preset = Object.entries(links).find(([,x]) => x[0] === panel.id && x[1] === classId && target === 95)
    selectButton(byId('presets'), preset && document.querySelector('[data-example="' + preset[0] + '"]'))
    choose('outcome-title', [prefix, put('span', ' · ', 'middle'),
      put('span', affected ? noun(affected, 'student') + ' displaced' : 'No students displaced', 'how-many')])
    label('outcome-lead', 'Before the cancellation, ' + number(panel.complete) + ' of ' + number(panel.n) +
      ' simulated students had complete schedules.' + (affected ? ' The last row aims to restore at least ' +
      goal + ' of ' + affected + '.' : ' Recovery does not apply in this scenario.'))
    choose('rows', plans.map(r => rowFor(r, cohort)))
    const code = matrix.reasons[row.bound_reason]
    const bound = row.global === row.upper ? 'The best possible recovery is ' + row.upper + ' of ' + affected +
      ' under these assumptions.' : 'The checked upper bound is ' + row.upper + ' of ' + affected + '.'
    let explanation = code === 'no_exposure' ? capText[code] : bound + ' ' + capText[code]
    if (row.moved) explanation += ' Restoring ' + row.global + ' involved moving ' + noun(row.moved,'other student') + '.'
    if (row.new) explanation += ' In addition, ' + noun(row.new,'previously unserved student') + ' gained a complete schedule.'
    label('bound', explanation)
    const approval = !affected ? 'No extra seats are needed here. This case is excluded from recovery rates.' :
      (restored >= goal ? (extra ? 'Reaching the ' + target + '% goal requires at least ' + noun(extra,'extra registration') + '.' :
        'The target is reachable without extra registrations.') : 'Even at the modeled room limits, this plan falls short by ' +
        noun(goal - restored,'student') + '.') +
      ' Only the canceled discussion can be replaced. The room-based maximum is ' + number(row.max_with_extra) + ' of ' + affected + '.'
    label('paid', approval)
    const harm = row['harm' + target], ease = row['ease' + target], days = row['days' + target]
    const copy = []
    if (restored > 0) {
      copy.push(put('p', 'Among the ' + restored + ' restored with the last strategy, ' + harm +
        ' faced a higher daily peak or more adjacent long classes than before the cancellation. Reassigning the same students at the same seat cost brings that number to ' +
        ease + '.'))
      copy.push(put('p', 'This follow-up protects eight individual measures while allowing attendance days to change. ' +
        noun(days, 'student') + ' had more days with class than in the initial seat-approval plan.'))
    } else {
      copy.push(put('p', 'No one was restored under the last strategy. There is no paired workload comparison.'))
    }
    copy.push(put('p', 'After the last strategy, ' + noun(plans[3].below, 'course-request group') +
      (plans[3].below === 1 ? ' falls' : ' fall') + ' below 95% completion. A group consists of students requesting the same course or pair of courses.'))
    choose('changes', copy)
    label('population', 'Paired requests assign ' + number(panel.paired) + ' econometrics registrations to simulated students also taking economic theory. Each person still counts once toward ' + number(panel.n) + '.')
    byId('class-source').href = section.url
    current = {
      evidence_type:matrix.evidence_type, pass_95:null, term:scope.term,
      publicScope:'UC Berkeley Economics only. Student demand is simulated. No institutional approval is implied.',
      section, scenario_id:panel.id, target_for_extra_seats:target, paired_percentage:panel.share,
      transfer_minutes:panel.walk, room_policy:panel.room, cohort,
      outcomes:plans.map(p => ({...p, hard_violations:0, newly_unserved:0,
        recovery_threshold:affected ? reaches(p.restored, affected, p.target) : null,
        sample_threshold:reaches(p.complete, panel.n)})),
      upper_bound_original_limits:row.upper, bound_reason:code, recovery_if_only_replacing_canceled:row.as_is,
      conditional_room_upper:row.max_with_extra,
      minimum_extra_for_target:affected && restored >= goal ? extra : null,
      paired_approval:restored ? {matched:restored, burden_increased_before:harm,
        burden_increased_after:ease, more_days_than_initial_approval:days} : null
    }
  }
  function preset(key) {
    const [id, ccn] = links[key]
    const panel = matrix.panels.find(p => p.id === id)
    byId('class').value = ccn
    byId('overlap').value = panel.share
    byId('walk').value = panel.walk
    byId('rooms').value = panel.room
    byId('goal').value = '95'
    renderRecord()
  }
  byId('controls').addEventListener('change', renderRecord)
  byId('presets').addEventListener('click', e => {
    const id = e.target.closest('button')?.dataset.example
    if (id) preset(id)
  })
  function saveJSON(value,filename) {
    const data = new Blob([JSON.stringify(value, null, 2) + '\n'], {type:'application/json'})
    const url = URL.createObjectURL(data)
    const a = put('a')
    a.href = url
    a.download = filename
    document.body.append(a)
    a.click()
    a.remove()
    setTimeout(() => URL.revokeObjectURL(url), 5000)
  }
  byId('save-replay').addEventListener('click', () => {
    saveJSON(current, current.scenario_id + '-ccn' + current.section.id + '-target' + current.target_for_extra_seats + '.json')
  })
  function showDistribution() {
    const entries = [['local','Reassign affected only'],['global','Allow others to move'],['r95','Allow extra seats']]
    choose('bars', entries.map(([key, caption]) => {
      const count = totals[key], box = put('div'), header = put('div', null, 'bar-head')
      header.append(put('span',caption), put('b',number(count) + ' / ' + number(totals.exposed)))
      const track = put('div', null, 'bar-track')
      track.setAttribute('aria-hidden','true')
      const ink = put('div')
      ink.style.setProperty('--value', (100 * count / totals.exposed) + '%')
      track.append(ink)
      box.append(header, track)
      return box
    }))
  }

  // Each institution is displayed in its own source frame. Missing values stay unknown.
  const schools = Object.fromEntries(scope.schools.map(s => [s.id,s]))
  const campusKeys = ['first','second']
  const formatDate = value => value ? new Date(value + 'T00:00:00Z').toLocaleDateString('en-US',
    {month:'short',day:'numeric',timeZone:'UTC'}).replace(' ', '\u00a0') : 'Unknown'
  const campusRows = [
    ['Calendar',s => s.system === 'semester' ? 'Semester' : 'Quarter'],
    ['Fall 2026 instruction',s => formatDate(s.first) + ' – ' + formatDate(s.last)],
    ['Undergrad students',s => number(s.undergrads) + ' (' + s.enrollment_year + ')'],
    ['Teaching staff',s => number(s.instructors) + ' (' + s.staff_year + ')'],
    ['Directory links across editions',s => number(s.links) + ' / ' + number(s.entries)],
    ['Entries with sample plans',s => number(s.samples)],
    ['Entries with course lists',s => number(s.named)],
    ['Sample with year and code',s => number(s.year_code)],
    ['Codes in all four sample years',s => number(s.four_year)],
    ['2027 rank and source',s => anchor(s.ranking.url,number(s.ranking.rank)+' · '+s.ranking.kind)],
    ['Full-campus result',() => 'Unverified'],
    ['Sources',s => {
      const set = document.createDocumentFragment()
      s.calendar.forEach((url,i) => {
        set.append(anchor(url, s.calendar.length === 1 ? 'Calendar' : i ? 'End date' : 'Start date'), ' · ')
      })
      set.append(anchor('https://nces.ed.gov/collegenavigator/?id=' + s.unit, 'IPEDS'))
      return set
    }]
  ]
  // Use actual calendar days. An unknown end date never becomes the end of the axis.
  const day = date => Date.parse(date + 'T00:00:00Z') / 86400000
  const axisStart = day('2026-08-01')
  const axisDays = day('2027-01-01') - axisStart
  const axisPct = days => (100 * days / axisDays) + '%'
  const selected = () => campusKeys.map(k => schools[byId(k).value])
  const systemName = s => s.system === 'semester' ? 'Semester' : 'Quarter'
  const institution = s => s.name.replace(' - ', ' – ')
  const sourceKey = key => 'read-' + key
  let previous = ['berkeley.edu','stanford.edu']

  function termRow(s) {
    const group = put('div', null, 'term-row')
    const top = put('div', null, 'term-labels')
    const title = put('h4',institution(s))
    title.append(put('span',systemName(s)))
    const dates = put('span',null,'term-dates')
    const range = formatDate(s.first) + ' – ' + formatDate(s.last)
    if (s.calendar.length === 1) {
      dates.append(anchor(s.calendar[0], range + ' ↗'))
    } else {
      dates.append(anchor(s.calendar[0],formatDate(s.first)), ' – ', anchor(s.calendar[1],formatDate(s.last) + ' ↗'))
    }
    for (const a of dates.children) {
      a.setAttribute('aria-label',s.name + ' calendar, ' + a.textContent.replace('↗','').trim())
    }
    top.append(title,dates)
    const rail = put('div',null,'term-track')
    rail.setAttribute('aria-hidden','true')
    const ink = put('span', null, s.last ? 'term-span' : 'start-mark')
    ink.style.left = axisPct(day(s.first) - axisStart)
    if (s.last) ink.style.width = axisPct(day(s.last) - day(s.first))
    rail.append(ink)
    group.append(top,rail,put('p',s.timing))
    return group
  }

  function sourceLine(page) {
    const entry = put('div',null,'source-entry')
    const head = put('div',null,'source-heading')
    const areas = page.notes.map(x => scope.atlas.topics[x.area])
    const host = new URL(page.url).hostname.replace(/^www\./,'')
    const cite = anchor(page.url, host + ' ↗')
    cite.setAttribute('aria-label',areas.join(' and ') + ' on ' + host + '. ' + page.notes[0].text)
    head.append(put('strong',areas.join(' + ')),cite)
    entry.append(head,...page.notes.map(note => put('p', note.text)))
    return entry
  }

  // A displayed interval cannot establish that the student can enroll or make the trip.
  let walkAssumption = null
  function transferStudy(plan,program) {
    const {gap,source,policy,bands,summary,courses} = plan
    const study = put('div')
    study.id = 'transfer-study'
    study.setAttribute('role','group')
    study.setAttribute('aria-labelledby','transfer-title')
    const title = put('h5','Could you make the next class?')
    title.id = 'transfer-title'
    title.tabIndex = -1
    const times = put('div',null,'transfer-times')
    for (const [time,description] of [[gap.end,gap.before + ' ends'],[gap.start,gap.after + ' starts']]) {
      const [hour,minute] = time.split(':')
      const stamp = put('time',(Number(hour)%12 || 12) + ':' + minute + (Number(hour) < 12 ? ' am' : ' pm'))
      stamp.dateTime = time
      const part = put('p')
      part.append(stamp,description)
      times.append(part)
    }
    const group = put('div',null,'switch')
    group.setAttribute('role','group')
    group.setAttribute('aria-label','Assumed walking time')
    const verdict = put('p')
    verdict.id = 'transfer-text'
    verdict.setAttribute('role','status')
    const update = (duration,button) => {
      const left = gap.minutes - duration
      walkAssumption = {program, assumed_minutes:duration, displayed_minutes:gap.minutes,
        remaining_minutes:left, actual_transfer:null, enrollment_permission:null}
      selectButton(group,button)
      verdict.textContent = (left === 0 ? 'No time to spare' :
        noun(Math.abs(left),'minute') + (left > 0 ? ' to spare' : ' short')) + ' with a ' + duration + '-minute walk.'
      verdict.className = left < 0 ? 'short' : ''
    }
    for (const duration of [5,10,15]) {
      const button = put('button',duration + ' min')
      button.type = 'button'
      button.dataset.uscWalk = duration
      button.setAttribute('aria-controls','transfer-text')
      button.onclick = () => update(duration,button)
      group.append(button)
    }
    update(10,group.children[1])
    const links = put('p',null,'study-links')
    links.append(anchor(source,'Fall 2026 schedule'),' · ',anchor(bands,'Course numbers'),' · ',anchor(policy,'Handbook, p. 69'))
    const matches = put('details')
    matches.append(put('summary',summary.with_fall_display + ' of ' + summary.printed_architecture_numbers +
      ' architecture numbers match the fall listing'))
    const list = put('ul')
    for (const course of courses.filter(row => row.section)) {
      const row = put('li')
      row.append(put('b',course.code),' · ' + course.section + ' · ' + course.schedule)
      list.append(row)
    }
    const other = courses.filter(row => !row.section).map(row => row.code)
    matches.append(put('p','Exact course numbers only. Each match shows a section and the published weekly time.'),list,
      put('strong','No exact match in this display'),
      put('p',other.join(', ') + '.','unmatched'),
      put('p','A missing number may appear in a different term or under a different suffix.'))
    study.append(put('p','USC · Fall 2026','eyebrow'),title,
      put('p','These courses appear together in year ' + gap.year + ', semester ' + gap.semester +
        ' of the sample plan. If both meet on the same Monday, the fall listing leaves ' + gap.minutes + ' minutes between them.'),
      times,put('strong','Try a walking time'),group,verdict,
      put('p','Room locations require sign-in. The walking time is an assumption.'),
      put('p',gap.before + ' is a graduate course. Undergraduate credit requires the instructor’s permission, prior approval from the major chair, written notice to Registration and a cumulative USC GPA of at least 2.0. ' +
        gap.after + ' shows a clearance symbol. Approvals and seats remain unverified.'),links,matches)
    return study
  }

  function unitStudy(plan) {
    const {degree,edition,units,terms,source} = plan
    const study = put('div',null,'unit-study')
    const heading = put('h5','Do the semester totals add up?')
    const intro = put('p')
    intro.append(anchor(source,degree + ' · ' + edition + ' plan'),
      ' lists ' + units + ' units. Semester numbers do not specify fall or spring.')
    const table = put('table')
    table.createCaption().textContent = 'Published units by year and semester'
    const headers = table.createTHead().insertRow()
    for (const text of ['Year','Sem. 1','Sem. 2','Total']) {
      const h = put('th',text)
      h.scope = 'col'
      headers.append(h)
    }
    const rows = table.createTBody()
    const findings = []
    for (const year of new Set(terms.map(t => t.year))) {
      const semesters = terms.filter(t => t.year === year)
      const cells = rows.insertRow()
      const label = put('th',year)
      label.scope = 'row'
      cells.append(label)
      for (const t of semesters) {
        const cell = put('td',t.printed)
        cells.append(cell)
        if (t.check === 'equal') continue
        const name = 'Year ' + t.year + ', semester ' + t.semester
        const detail = t.check === 'within_range' ?
          ' falls within the elective range of ' + t.minimum + '–' + t.maximum + ' units.' :
          ' has ' + t.minimum + ' units on the course lines. The heading says ' + t.printed + '. The difference remains unresolved.'
        const note = put('p',name + detail,t.check === 'within_range' ? 'range' : 'discrepancy')
        note.id = 'finding-' + year + '-' + t.semester
        cell.className = note.className
        cell.setAttribute('aria-describedby',note.id)
        findings.push(note)
      }
      cells.append(put('td',semesters.reduce((sum,t) => sum + t.printed,0)))
    }
    if (!findings.length) findings.push(put('p','All ' + terms.length + ' semester totals match the listed course units.'))
    study.append(heading,intro,table,...findings)
    if (plan.fall) {
      const examples = put('details')
      const list = put('ol',null,'sample-numbers')
      for (const item of plan.fall.examples) {
        const row = put('li')
        row.append('Year ' + item.year + ', sem. ' + item.semester + ' · ',anchor(item.url,'ARCH ' + item.number))
        list.append(row)
      }
      examples.append(put('summary','See one example course per semester'),
        put('p','These numbers come from the sample plan. A link cannot establish when a course will run.'),list)
      study.append(examples)
    }
    return study
  }

  // A dated course requirement cannot turn an unnumbered term into a course example.
  function reviewTerms(review) {
    const body = put('div',null,'review-terms')
    const load = review.kind === 'load_only'
    body.append(put('b',load ? 'Term loads · course units' : 'Selected course codes by term'))
    const table = put('table')
    table.append(put('caption',load ? 'The plan gives loads only. No course codes are assigned to terms.' :
      'A dash means no course code was selected for this term. Other classes may appear in the catalog.'))
    const top = table.createTHead().insertRow()
    for (const h of ['Year','Fall','Spring']) {
      const cell = put('th',h)
      cell.scope = 'col'
      top.append(cell)
    }
    const terms = table.createTBody()
    for (let i=0;i<review.terms.length;i+=2) {
      const row = terms.insertRow()
      const name = put('th',review.terms[i][0])
      name.scope = 'row'
      row.append(name)
      for (const term of review.terms.slice(i,i+2)) {
        const cell = put('td',term[2] ?? '—')
        if (term[2] == null) cell.setAttribute('aria-label','No code selected')
        row.append(cell)
      }
    }
    body.append(table)
    return body
  }

  function addPages(node, source) {
    if (!source.pages?.length) return
    const list=put('span',source.pages.length===1 ? 'Page' : 'Pages','source-pages')
    for (const n of source.pages) {
      const a=anchor(source.url+'#page='+n,n)
      a.setAttribute('aria-label','Page '+n+' · '+source.section)
      list.append(a)
    }
    node.append(list)
  }

  function programReview(s) {
    const box = byId('program-review')
    const menu = byId('program-choice')
    const extra = byId('semester-review')
    walkAssumption = null
    extra.hidden = true
    extra.replaceChildren()
    box.open = false
    box.hidden = !s.programs.length
    choose('program-evidence',[])
    chooseList('program-choice',s.programs.map(p => p.id),id => s.programs.find(p => p.id === id).name)
    menu.onchange = null
    if (box.hidden) return
    label('program-title','Trace the evidence for ' + noun(s.programs.length,'program entry','program entries'))
    menu.onchange = () => {
      const p = s.programs[menu.selectedIndex]
      const parts = [put('strong',p.name),put('p',p.caption),anchor(p.directory,'Original listing')]
      if (!p.references.length) parts.push(put('p',p.status==='excluded' ?
        'Graduate program · no undergraduate credit.' : 'Conflicting identity · no curriculum credit.','uncredited'))
      for (const ref of p.references) {
        const line = put('p',null,'credited-link')
        line.append(anchor(ref.url,ref.label + ' · ' + new URL(ref.url).hostname))
        addPages(line,ref)
        parts.push(line)
        if (p.recheck) {
          parts.push(reviewTerms(p.recheck))
          if (p.recheck.kind==='load_only') {
            const examples=put('p','Examples in the requirements')
            for (const code of ref.codes) examples.append(' · ',put('span',code,'code-text'))
            parts.push(examples)
          }
        } else if (ref.sample.length) {
          parts.push(put('p','Selected courses by term, drawn from this sample plan.'))
          const terms = put('ol')
          for (const [year,term,code] of ref.sample) terms.append(put('li','Year ' + year + ' ' + term + ' · ' + code))
          parts.push(terms)
        } else if (ref.codes.length) {
          parts.push(put('p','Course examples · ' + ref.codes.join(', ')))
        }
      }
      if (p.recheck) {
        for (const src of p.recheck.checks) {
          const line = put('p',null,'identity-check')
          line.append(anchor(src.url,'Identity check · '+(src.edition || 'undated')), ' · '+src.section)
          addPages(line,src)
          parts.push(line)
        }
        const note = put('p',null,'unconfirmed-link')
        note.append(anchor(p.candidate.url,'Earlier lead'),' · Excluded from the evidence count. Reviewed again '+p.recheck.checked+'.')
        parts.push(note)
        const back = put('a','Find another entry ↑','back-program')
        back.href='#directory'
        back.addEventListener('click',event=>{
          event.preventDefault()
          byId('period').focus({preventScroll:true})
          byId('directory').scrollIntoView({block:'start'})
        })
        parts.push(back)
      }
      choose('program-evidence',parts)
      walkAssumption = null
      extra.replaceChildren()
      const plan = p.semester_check
      extra.hidden = !plan
      if (plan?.fall) extra.append(transferStudy(plan.fall,p.id))
      if (plan) {
        const back = put('button','Choose another USC program ↑','back-program')
        back.type = 'button'
        back.setAttribute('aria-controls','program-choice')
        back.onclick = () => {
          menu.focus()
          menu.scrollIntoView({block:'start'})
        }
        extra.append(unitStudy(plan),back)
      }
    }
    menu.onchange()
  }
  function readSources(index) {
    const s = selected()[index]
    programReview(s)
    campusKeys.forEach((k,i) => byId(sourceKey(k)).setAttribute('aria-pressed',String(i === index)))
    label('source-name',institution(s))
    label('open-question','What remains unverified')
    label('evidence-gap',s.need)
    const q=s.request
    choose('request-source',[anchor(q.url,q.locator),put('p',q.period+' · '+q.signal),
      put('p','Still needed · '+q.required)])
    label('campus-checks',number(scope.scenarios.length) + ' campus-wide checks pending. Both the number of students needing a schedule and the number fully served are unknown.')
    const extra = p => p.notes.every(n => n.area === 'Measures')
    const more = s.pages.filter(extra)
    choose('source-pages',s.pages.filter(p => !extra(p)).map(sourceLine))
    byId('extra-sources').open = false
    byId('extra-sources').hidden = !more.length
    label('extra-title','More on registration · ' + noun(more.length,'source'))
    choose('measure-pages',more.map(sourceLine))
  }

  function compare(index) {
    // If an institution is already selected on the opposite side, swap the pair.
    if (byId('first').value === byId('second').value) {
      byId(campusKeys[1-index]).value = previous[index]
    }
    const pair = selected()
    previous = pair.map(s => s.id)
    pair.forEach((s,i) => {
      label('school-' + (i+1), s.name)
      label(sourceKey(campusKeys[i]),institution(s))
    })
    const gap = Math.abs(day(pair[0].first) - day(pair[1].first))
    label('start-difference',gap ? 'Classes start ' + noun(gap,'day') + ' apart.' : 'Classes start on the same day.')
    choose('date-ranges', pair.map(termRow))
    choose('comparison', campusRows.map(([title,value]) => {
      const tr = put('tr')
      const th = put('th',title)
      th.scope = 'row'
      tr.append(th)
      pair.forEach(s => {
        const cell = put('td')
        cell.append(value(s))
        tr.append(cell)
      })
      return tr
    }))
    readSources(index)
  }

  campusKeys.forEach((id,i) => {
    chooseList(id,Object.keys(schools),key => schools[key].name)
    byId(id).value = previous[i]
    byId(id).addEventListener('change',() => compare(i))
    byId(sourceKey(id)).addEventListener('click',() => readSources(i))
  })
  function openProgram(school, pid, transfer=false) {
    const active = selected().indexOf(school)
    if (active < 0) {
      byId('first').value = school.id
      compare(0)
    } else readSources(active)
    const menu = byId('program-choice')
    menu.value = pid
    menu.onchange()
    byId('program-review').open = true
    byId(transfer ? 'transfer-title' : 'program-choice').focus({preventScroll:true})
    byId(transfer ? 'transfer-study' : 'school-evidence').scrollIntoView({block:'start'})
  }
  byId('try-usc').addEventListener('click', () => {
    const school = schools['usc.edu']
    openProgram(school,school.programs.find(p => p.semester_check?.fall).id,true)
  })

  function directoryFinder() {
    const count=scope.directory_counts, totals=count.metrics, added=scope.review_cohort
    const rank=scope.ranking, update=scope.added_program_editions.status
    label('ranking-note',rank.edition+' U.S. News National Universities · The study includes ties through rank '+
      rank.threshold+'. '+rank.tied+' universities share rank '+rank.cut+'. The next position is '+rank.next+
      '. Three published lists agreed. The publisher’s full table remains unverified.')
    choose('directory-totals',[put('strong',number(totals.evidence.program_ids)+' of '+number(count.listed)),
      ' entries have sources across editions. The fall 2026 total is unknown. Across '+
      totals.sample_with_four_year_codes.checked_schools+' schools checked, ',
      put('strong',number(totals.sample_with_four_year_codes.program_ids)),
      ' entries have course codes in all four years of one sample.'])
    label('directory-note','Across '+added.schools+' campuses, '+added.linked+' of '+added.reviewed+
      ' gaps now have a source. '+added.current+' cite fall 2026 or 2026–27. '+added.multiple+
      ' span multiple periods. The newly added four-year example dates to 2008–10.')
    const all=scope.schools.flatMap(s => s.programs.map(p=>({s,p})))
    const options=[
      ['latest','Latest review',x=>!!x.p.recheck,update.current+' current Penn entry, '+update.historical+
        ' historical Carnegie Mellon entries, '+update.conflict+' conflicting identities and one graduate program.'],
      ['current','Fall 2026 or 2026–27',null,'An explicit edition or fall date applies. Other years may have different requirements.'],
      ['historical','Earlier editions',null,'Historical documents cannot establish current program requirements.'],
      ['cohort','Entry cohort',null,'Applicability depends on the year the student entered the program.'],
      ['future','Future programs',null,'These entries describe programs after fall 2026.'],
      ['undated','No date stated',null,'The source gives no confirmed edition for this entry.'],
      ['missing','No undergraduate match',x=>!x.p.references.length,'Conflicting names and graduate entries stay in the original denominator.'],
      ['all','All reviewed entries',()=>true,added.multiple+' entries have sources in multiple periods. Each appears once in this list.']
    ]
    const byPeriod = new Map()
    const finder=byId('find-program'), period=byId('period')
    for (const [key,title,predicate,help] of options) {
      const visible=all.filter(predicate || (x=>x.p.references.some(r=>r.period===key)))
      byPeriod.set(key,{visible,help})
      period.add(new Option(title+' ('+visible.length+')',key))
    }
    const active=()=>byPeriod.get(period.value).visible[finder.selectedIndex]
    function name() {
      const {s,p}=active()
      label('found-name',institution(s)+' · '+p.name)
    }
    function updateList() {
      const {visible,help}=byPeriod.get(period.value)
      label('period-help',help)
      choose('find-program',visible.map(({s,p}) => new Option(s.id+' · '+p.name,p.id)))
      name()
    }
    period.addEventListener('change',updateList)
    finder.addEventListener('change',name)
    byId('inspect').addEventListener('click',()=>openProgram(active().s,active().p.id))
    updateList()
  }
  byId('save-comparison').addEventListener('click', () => {
    const pair = selected()
    const payload = {
      type: 'institutional_comparison', term: scope.term, directory: scope.directory,
      evidence_type: scope.atlas.evidence_type, status: 'unverified', pass_95: null,
      source_review: scope.atlas, added_program_editions: scope.added_program_editions,
      review_cohort: scope.review_cohort, directory_counts: scope.directory_counts,
      request_review: scope.request_review, ranking: scope.ranking,
      conditional_walk: byId('program-review').open ? walkAssumption : null,
      required_scenarios: scope.scenarios, schools: pair,
      note: 'Campus demand and resource availability remain unverified. Directory entries can span editions. Calendar boundaries do not imply daily meetings.'
    }
    saveJSON(payload,'comparison-' + pair.map(s => s.id).join('-') + '.json')
  })
  directoryFinder()
  compare(0)
  showWeek('compact')
  preset('highlight')
  showDistribution()
})()
