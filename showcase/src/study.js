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
    ['Directory entries linked',s => number(s.links) + ' / ' + number(s.entries)],
    ['Entries with sample plans',s => number(s.samples)],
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

  function programReview(s) {
    const box = byId('program-review')
    const menu = byId('program-choice')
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
      if (!p.references.length) parts.push(put('p','No direct curriculum link confirmed.'))
      for (const ref of p.references) {
        const line = put('p')
        line.append(anchor(ref.url,ref.label + ' · ' + new URL(ref.url).hostname))
        parts.push(line)
        if (ref.sample.length) {
          parts.push(put('p','Selected courses by term, drawn from this sample plan.'))
          const terms = put('ol')
          for (const [year,term,code] of ref.sample) terms.append(put('li','Year ' + year + ' ' + term + ' · ' + code))
          parts.push(terms)
        } else if (ref.codes.length) {
          parts.push(put('p','Course examples · ' + ref.codes.join(', ')))
        }
      }
      choose('program-evidence',parts)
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
    const added = scope.added_program_editions
    label('directory-note','Across ' + added.reviewed_schools + ' campuses, the latest review found direct material for ' +
      added.status.linked + ' of ' + added.reviewed + ' previously unlinked entries. Of these, ' +
      added.by_period.current.evidence + ' have fall 2026 or 2026–27 evidence and ' +
      added.by_period.future.evidence + ' describe future programs.')
    readSources(index)
  }

  campusKeys.forEach((id,i) => {
    chooseList(id,Object.keys(schools),key => schools[key].name)
    byId(id).value = previous[i]
    byId(id).addEventListener('change',() => compare(i))
    byId(sourceKey(id)).addEventListener('click',() => readSources(i))
  })
  byId('save-comparison').addEventListener('click', () => {
    const pair = selected()
    const payload = {
      type: 'institutional_comparison', term: scope.term, directory: scope.directory,
      evidence_type: scope.atlas.evidence_type, status: 'unverified', pass_95: null,
      source_review: scope.atlas, added_program_editions: scope.added_program_editions,
      required_scenarios: scope.scenarios, schools: pair,
      note: 'Campus demand and resource availability remain unverified. Directory entries can span editions. Calendar boundaries do not imply daily meetings.'
    }
    saveJSON(payload,'comparison-' + pair.map(s => s.id).join('-') + '.json')
  })
  compare(0)
  showWeek('compact')
  preset('highlight')
  showDistribution()
})()
