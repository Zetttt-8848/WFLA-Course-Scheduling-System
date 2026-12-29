// Local browser regression. Run from the repository root with Playwright available.
'use strict'
const {chromium} = require('playwright')
const {mkdir, copyFile, readFile, writeFile} = require('node:fs/promises')
const {resolve, join} = require('node:path')
const {pathToFileURL} = require('node:url')
const assert = require('node:assert/strict')

async function verifyAllCases(page) {
  // Check every Cartesian combination in bounded chunks, including the zero-exposure cases.
  const totals = {cases:0, undefined:0, gains:0, justBelow:0}
  for (let index = 0; index < 18; index++) {
    const part = await page.evaluate(i => {
      const get = id => document.getElementById(id)
      const {matrix} = JSON.parse(get('evidence').textContent)
      const p = matrix.panels[i]
      const counts = {cases:0, undefined:0, gains:0, justBelow:0}
      get('overlap').value = p.share
      get('walk').value = p.walk
      get('rooms').value = p.room
      const error = detail => { throw Error(p.id + ' / ' + get('class').value + ': ' + detail) }
      const pair = (n,d) => [n,d].map(x => x.toLocaleString('en-US')).join(' / ')
      const cell = (el,n,d,goal) => {
        if (!d) {
          if (el.textContent !== 'Not applicable') error('undefined percentage')
          return
        }
        const ok = 100*n >= goal*d
        if (el.querySelector('strong').textContent !== pair(n,d)) error('wrong numerator or denominator')
        const stamp = el.querySelector('.rate')
        if (stamp.classList.contains('reached') !== ok) error('rounded pass')
        const display = Number.parseFloat(stamp.textContent)
        if (!Number.isFinite(display) || (display >= goal) !== ok || Math.abs(display - 100*n/d) > .05001) {
          error('misleading percentage')
        }
        if (!ok && 100*n/d >= 94.95 && goal === 95) counts.justBelow++
      }
      matrix.sections.forEach((s,j) => {
        get('class').value = s.id
        const d = Object.fromEntries(matrix.headers.map((k,t) => [k,p.rows[j][t]]))
        for (const goal of [95,100]) {
          get('goal').value = goal
          get('goal').dispatchEvent(new Event('change',{bubbles:true}))
          const rows = Array.from(get('rows').children)
          if (!get('outcome-title').textContent.includes(s.course) ||
              !get('outcome-title').textContent.includes(s.section) ||
              get('class-source').getAttribute('href') !== s.url || rows.length !== 4) error('wrong event')
          const plans = [[0,0,0,0], [d.local,0,0,0], [d.global,d.moved,0,d.new],
            [d['r'+goal],0,d['extra'+goal],0]]
          plans.forEach(([n,m,extra,gain],r) => {
            const cols = rows[r].cells
            cell(cols[1],n,d.affected,r === 3 ? goal : 95)
            if (cols[2].textContent !== String(m) || cols[3].textContent !== String(extra)) error('wrong cost')
            cell(cols[4],p.complete - d.affected + n + gain,p.n,95)
          })
          if (!d.affected) counts.undefined++
          if (d.new) counts.gains++
          if (['bound','paid','changes','population'].some(k => /undefined|NaN|\bnull\b/.test(get(k).textContent))) {
            error('missing explanation')
          }
          counts.cases++
        }
      })
      return counts
    },index)
    for (const k of Object.keys(totals)) totals[k] += part[k]
  }
  assert.equal(totals.cases, 6228)
  assert.equal(totals.undefined, 484)
  assert.equal(totals.gains, 72)
  assert(totals.justBelow > 0)
  return totals
}

async function verifySchools(page) {
  const pairs = await page.evaluate(() => {
    const get = id => document.getElementById(id)
    const {scope} = JSON.parse(get('evidence').textContent)
    for (let i = 0; i < scope.schools.length; i++) {
      const a = scope.schools[i], b = scope.schools[(i+1) % scope.schools.length]
      get('first').value = a.id
      get('second').value = b.id
      get('second').dispatchEvent(new Event('change',{bubbles:true}))
      const rows = get('comparison').children
      ;[a,b].forEach((s,j) => {
        const k = j + 1
        const cell = r => rows[r].cells[k]
        const count = x => x == null ? 'Unknown' : String(x)
        if (get('school-' + k).textContent !== s.name ||
            !cell(2).textContent.includes(s.undergrads.toLocaleString('en-US')) ||
            !cell(3).textContent.includes(s.instructors.toLocaleString('en-US')) ||
            cell(4).textContent !== s.links + ' / ' + s.entries ||
            cell(5).textContent !== count(s.samples) || cell(6).textContent !== count(s.named) ||
            cell(7).textContent !== count(s.year_code) || cell(8).textContent !== count(s.four_year) ||
            cell(9).firstElementChild.getAttribute('href') !== s.ranking.url ||
            cell(9).textContent !== s.ranking.rank + ' · ' + s.ranking.kind ||
            cell(10).textContent !== 'Unverified' ||
            !cell(11).lastElementChild.href.endsWith('=' + s.unit) ||
            cell(11).firstElementChild.getAttribute('href') !== s.calendar[0] ||
            (!s.last && !cell(1).textContent.includes('Unknown'))) throw Error(s.name)
      })
    }
    return scope.schools.length
  })
  assert.equal(pairs, 41)
  return pairs
}

async function verifySourceAtlas(page) {
  return page.evaluate(() => {
    const get = id => document.getElementById(id)
    const {scope} = JSON.parse(get('evidence').textContent)
    const rangeRows = get('date-ranges').children
    const loaded = new Set(), addresses = new Set()
    let notes = 0, pairs = 0
    let programs = 0, references = 0, leads = 0, worksheets = 0, semesters = 0
    let rechecks = 0, terms = 0, pending = 0, channels = 0
    for (const s of scope.schools) {
      for (const other of scope.schools) {
        if (s.id === other.id) continue
        get('first').value = s.id
        get('second').value = other.id
        get('second').dispatchEvent(new Event('change',{bubbles:true}))
        const gap = Math.abs(Date.parse(s.first)-Date.parse(other.first)) / 86400000
        const expected = !gap ? 'on the same day' : gap + (gap===1?' day':' days') + ' apart'
        if (!get('start-difference').textContent.includes(expected)) throw Error('Calendar gap')
        ;[s,other].forEach((school,i)=>{
          const row = rangeRows[i]
          if (!row.textContent.includes(school.timing) ||
              row.querySelector('a').getAttribute('href') !== school.calendar[0]) throw Error('Calendar note')
          const bar = row.querySelector('.term-track span')
          const pos = 100*(Date.parse(school.first)-Date.parse('2026-08-01'))/86400000/153
          const days = (Date.parse(school.last)-Date.parse(school.first))/86400000
          if (Math.abs(parseFloat(bar.style.left)-pos)>.001 || (!school.last && bar.style.width) ||
              (school.last && Math.abs(parseFloat(bar.style.width)-100*days/153)>.001)) throw Error('Term scale')
        })
        if (get('read-second').getAttribute('aria-pressed')!=='true' ||
            get('evidence-gap').textContent!==other.need) throw Error('Wrong active campus')
        pairs++
        if (loaded.has(s.id)) continue
        loaded.add(s.id)
        get('read-first').click()
        const channel = get('request-source')
        if (channel.querySelector('a').getAttribute('href')!==s.request.url ||
            !['signal','period','required','locator'].every(k=>channel.textContent.includes(s.request[k])))
          throw Error('Lost the registration source')
        channels++
        const menu = get('program-choice')
        if (menu.options.length !== s.programs.length || get('program-review').hidden !== !s.programs.length)
          throw Error('Stale or missing program choices')
        for (const p of s.programs) {
          menu.value = p.id
          menu.dispatchEvent(new Event('change',{bubbles:true}))
          const evidence = get('program-evidence')
          const extra = get('semester-review')
          if (evidence.querySelector('strong').textContent !== p.name || !evidence.textContent.includes(p.caption) ||
              extra.hidden === !!p.semester_check || (!p.semester_check && extra.childElementCount))
            throw Error('Wrong program attached to the comparison')
          const links = [...evidence.querySelectorAll('.credited-link > a')].map(a => a.getAttribute('href'))
          const lead = evidence.querySelector('.unconfirmed-link a')
          if (links.length !== p.references.length || p.references.some((r,i)=>r.url !== links[i]) ||
              !!lead !== !!p.recheck || lead?.getAttribute('href') !== p.candidate?.url ||
              !!evidence.querySelector('.uncredited') === !!links.length)
            throw Error('Program source not matched to its actual status')
          for (const a of get('program-review').querySelectorAll('a')) {
            if (a.getAttribute('href')==='#directory' && a.classList.contains('back-program')) continue
            if (a.protocol!=='https:' || a.target!=='_blank' || !a.relList.contains('noreferrer') ||
                !a.relList.contains('noopener')) throw Error('Unexpected program link')
          }
          if (p.recheck) {
            rechecks++
            const checks=[...evidence.querySelectorAll('.identity-check > a')].map(a=>a.getAttribute('href'))
            if (checks.length!==p.recheck.checks.length || p.recheck.checks.some((r,i)=>r.url!==checks[i]))
              throw Error('Missing identity check')
            const pageLinks=[...evidence.querySelectorAll('.source-pages a')].map(a=>a.getAttribute('href'))
            const targets=[...p.references,...p.recheck.checks].flatMap(src=>src.pages.map(n=>src.url+'#page='+n))
            if (pageLinks.length!==targets.length || pageLinks.some((v,i)=>v!==targets[i]))
              throw Error('Wrong PDF page')
            const cells=[...evidence.querySelectorAll('.review-terms tbody td')].map(c=>c.textContent)
            const expected=(p.recheck.terms || []).map(r=>String(r[2] ?? '—'))
            if (String(cells)!==String(expected)) throw Error('Term loads, codes or unknowns lost')
            if (!links.length) pending++
            terms+=cells.length
          }
          if (p.semester_check) {
            const plan = p.semester_check
            const values = [...extra.querySelectorAll('tbody tr')].flatMap(row => {
              const [year,one,two,sum] = [...row.children].map(x => Number(x.textContent))
              if (one + two !== sum) throw Error('Incorrect units')
              return [[year,1,one],[year,2,two]]
            })
            if (values.length !== plan.terms.length || values.some(([year,sem,value],i) => {
              const term = plan.terms[i]
              return term.year!==year || term.semester!==sem || term.printed!==value
            }) || !!plan.fall !== !!get('transfer-study')) throw Error('Stale study or wrong semester')
            worksheets++
            semesters += values.length
          }
          programs++
          references += links.length
          if (lead) leads++
        }
        const pages = [...get('school-evidence').querySelectorAll('.source-entry')]
        if (pages.length!==s.pages.length || get('evidence-gap').textContent!==s.need ||
            !get('campus-checks').textContent.includes(String(scope.scenarios.length))) throw Error('Campus scope')
        for (const src of s.pages) {
          const entry = pages.find(e=>e.querySelector('a').getAttribute('href')===src.url)
          if (!entry || addresses.has(src.url)) throw Error('Source loss or duplicate')
          addresses.add(src.url)
          const anchor = entry.querySelector('a')
          if (anchor.protocol!=='https:' || anchor.target!=='_blank' ||
              !anchor.relList.contains('noreferrer') || !anchor.relList.contains('noopener')) throw Error('Unsafe link')
          const findings = [...entry.querySelectorAll('p')]
          if (src.notes.length!==findings.length) throw Error('Wrong observation count')
          src.notes.forEach((note,j)=>{
            if (note.text!==findings[j].textContent ||
                !entry.textContent.includes(scope.atlas.topics[note.area])) throw Error('Misplaced observation')
            notes++
          })
        }
      }
    }
    if (pairs!==scope.schools.length*(scope.schools.length-1) || notes!==scope.atlas.observations ||
        addresses.size!==scope.atlas.urls) throw Error('Incomplete pair verification')
    if (programs!==115 || references!==127 || leads!==9 || worksheets!==3 || semesters!==26 ||
        rechecks!==9 || terms!==28 || pending!==5 || channels!==41)
      throw Error('Missing program checks')
    return {orderedPairs:pairs,pages:addresses.size,observations:notes,programs,references,leads,worksheets,
      semesters,rechecks,terms,pending,channels}
  })
}

async function verifyPeriods(page) {
  const totals = await page.evaluate(() => {
    const get=id=>document.getElementById(id)
    const change=(id,value)=>{
      get(id).value=value
      get(id).dispatchEvent(new Event('change',{bubbles:true}))
    }
    const {scope}=JSON.parse(get('evidence').textContent)
    const all=scope.schools.flatMap(s=>s.programs.map(p=>({s,p})))
    const counts={}
    for (const option of get('period').options) {
      const period=option.value
      change('period',period)
      const rows=all.filter(({p})=>period==='latest'?p.recheck:period==='missing'?!p.references.length:
        period==='all'||p.references.some(r=>r.period===period))
      const found=[...get('find-program').options]
      if (found.length!==rows.length || !option.textContent.endsWith('('+rows.length+')') ||
          !rows.every(({p},i)=>p.id===found[i].value)) throw Error('Wrong inclusion in '+period)
      for (const {s,p} of rows) {
        change('find-program',p.id)
        if (!get('found-name').textContent.includes(p.name)) throw Error('Hidden entry title')
        if (period!=='all') continue
        get('inspect').click()
        if (get('program-choice').value!==p.id || !get('program-review').open ||
            document.activeElement!==get('program-choice') ||
            !get('source-name').textContent.includes(s.name.replace(' - ',' – ')))
          throw Error('Program finder lost focus or selected the wrong school')
      }
      counts[period]=rows.length
    }
    return counts
  })
  assert.deepEqual(totals,{latest:9,current:22,historical:32,cohort:4,future:3,undated:54,missing:5,all:115})
  return totals
}

async function geometry(page) {
  const defects = await page.evaluate(() => {
    const found = []
    if (document.documentElement.scrollWidth > innerWidth) found.push('viewport overflow')
    const visible = document.querySelectorAll('header,main,section,article,table,td,th,label,select,button,h1,h2,h3,summary,.meeting,.week-figures,#directory p,#program-evidence p,#request-source,.companion a')
    for (const e of visible) {
      const box = e.getBoundingClientRect()
      if (!e.clientWidth || (innerWidth <= 720 && e.closest('.results thead'))) continue
      if (e.scrollWidth > e.clientWidth + 1 || box.left < -1 || box.right > innerWidth + 1) {
        found.push([e.tagName,e.className,e.id,e.clientWidth,e.scrollWidth])
      }
    }
    const grid = document.querySelector('.week-grid').getBoundingClientRect()
    const hour = document.querySelector('.grid-row').getBoundingClientRect().height
    const x = document.querySelector('.week-blocks').getBoundingClientRect()
    if (Math.abs(grid.height - hour*5) > .5) found.push('hour grid mismatch')
    for (const block of document.querySelectorAll('.meeting')) {
      const rect = block.getBoundingClientRect()
      const date = new Date(block.querySelector('time').dateTime)
      const top = grid.top + (date.getHours()-11 + date.getMinutes()/60)*hour
      const midpoint = x.left + (date.getDay()-.5)*x.width/5
      if (Math.abs(rect.top - top) > .5 || Math.abs(rect.height - hour*50/60) > .5 ||
          Math.abs((rect.left+rect.right)/2-midpoint) > .5 || rect.bottom > grid.bottom+.5) {
        found.push(block.title)
      }
    }
    const note = document.querySelector('.resource-note')
    if (!note.clientHeight || !note.textContent.includes('23 hypothetical extra registrations')) found.push('missing approval')
    return found
  })
  assert.deepEqual(defects, [], JSON.stringify(defects))
}

async function touchStudy(browser,file,output,outside,errors) {
  const widths=[390,320]
  const ctx=await browser.newContext({offline:true,acceptDownloads:true,locale:'en-US',
    viewport:{width:390,height:844},timezoneId:'America/Los_Angeles',serviceWorkers:'block',
    isMobile:true,hasTouch:true,deviceScaleFactor:1})
  await ctx.route(/^https?:/,r=>{outside.push(r.request().resourceType());return r.abort()})
  try {
    const page=await ctx.newPage()
    page.on('pageerror',e=>errors.push(e.message))
    page.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,200))})
    await page.goto(pathToFileURL(file).href)
    for(const width of widths) {
      await page.setViewportSize({width,height:844})
      await page.locator('a[href="#directory"]').first().tap()
      await page.locator('#period').selectOption('latest')
      await page.locator('#find-program').selectOption('cmu.edu/p/e8086913ac6220533702')
      await page.locator('#inspect').tap()
      assert.equal(await page.locator('.review-terms tbody tr:nth-child(2) td').first().innerText(),'—')
      assert.equal(await page.locator('.review-terms tbody tr:nth-child(2) td').last().innerText(),'—')
      assert.equal(await page.locator('.review-terms [aria-label="No code selected"]').count(),5)
      assert.match(await page.locator('.credited-link > a').innerText(), /2025-26/)
      await geometry(page)
      await page.screenshot({path:join(output,'touch-history-'+width+'.png')})
      await page.locator('#program-evidence .back-program').tap()
      await page.locator('#period').selectOption('current')
      await page.locator('#find-program').selectOption('upenn.edu/p/8e6ab95e5c4479d2323f')
      await page.locator('#inspect').tap()
      assert.match(await page.locator('.review-terms').innerText(),/course units/)
      assert.match(await page.locator('.code-text').first().innerText(),/MELC 0001/)
      await geometry(page)
      await page.locator('a[href="#full-study"]').tap()
      const done=page.waitForEvent('download')
      await page.locator('#save-rights').tap()
      const item=await done
      assert.equal(item.suggestedFilename(),'WFLA-full-schedules.html')
      assert.equal(await item.failure(),null)
    }
  } finally { await ctx.close() }
  return widths
}

async function main() {
  const output = resolve(process.argv[2] || 'output/dec27/showcase')
  const solo = join(output,'offline')
  await mkdir(solo,{recursive:true})
  const file = join(solo,'index.html')
  await copyFile(resolve(__dirname,'../../showcase/index.html'),file)
  const browser = await chromium.launch({headless:true,channel:process.env.WFLA_TEST_BROWSER || undefined})
  const errors = [], outside = []
  try {
    const ctx = await browser.newContext({offline:true,acceptDownloads:true,locale:'en-US',
      viewport:{width:1280,height:900},timezoneId:'America/Los_Angeles',serviceWorkers:'block'})
    await ctx.route(/^https?:/,r => {outside.push(r.request().resourceType());return r.abort()})
    const page = await ctx.newPage()
    page.setDefaultTimeout(30000)
    page.on('pageerror',e => errors.push(e.message))
    page.on('console',m => {if(m.type() === 'error') errors.push(m.text().slice(0,200))})
    await page.goto(pathToFileURL(file).href)
    const snap = name => page.screenshot({path:join(output,name+'.png'),animations:'disabled'})
    const go = async id => page.locator(id).evaluate(e => e.scrollIntoView({block:'start'}))
    const choice = async (key,value) => page.locator('#'+key).selectOption(String(value))
    const week = async (key,peak,days) => {
      const button = page.locator('[data-week="'+key+'"]')
      await button.click()
      assert.equal(await button.getAttribute('aria-pressed'),'true')
      assert.equal(await page.locator('#peak').textContent(),String(peak))
      assert.equal(await page.locator('#days').textContent(),String(days))
      await geometry(page)
    }
    const preset = async key => page.locator('[data-example="'+key+'"]').click()
    assert.equal(await page.locator('#class option').count(),173)
    assert.equal(await page.locator('#first option').count(),41)
    assert.equal(await page.locator('#second option').count(),41)
    assert.equal(await page.locator('#class').inputValue(),'26166')
    assert.equal(await page.locator('#peak').textContent(),'100')
    await page.keyboard.press('Tab')
    assert.equal(await page.evaluate(() => document.activeElement.className),'skip')
    await page.keyboard.press('Enter')
    await page.locator('[data-week="spread"]').focus()
    await page.keyboard.press('Space')
    assert.equal(await page.locator('#peak').textContent(),'50')
    await week('before',50,54)
    assert.equal(await page.locator('.meeting').count(),4)
    await week('compact',100,40)
    assert.equal(await page.locator('.meeting').count(),5)
    await page.locator('#week-info summary').click()
    assert((await page.locator('#meetings').innerText()).includes('Social Sciences Building 60'))
    await page.locator('#week-info summary').click()
    await go('#top')
    await snap('desktop')
    await week('spread',50,54)
    await snap('week-spread')
    await page.locator('.action').click()
    await snap('closures')
    await preset('ripple')
    assert.equal(await page.locator('.global td:nth-child(3)').textContent(),'30')
    assert.equal(await page.locator('.global td strong').first().textContent(),'30 / 30')
    await preset('shortage')
    assert.equal(await page.locator('.paid td strong').first().textContent(),'10 / 30')
    await preset('empty')
    assert.equal(await page.locator('.paid td').first().textContent(),'Not applicable')
    await preset('highlight')
    await choice('goal',100)
    assert.equal(await page.locator('.paid td strong').first().textContent(),'24 / 24')
    const waiting = page.waitForEvent('download')
    await page.locator('#save-replay').click()
    const download = await waiting
    assert.equal(download.suggestedFilename(),'econ-050-walk15-isolate-ccn26166-target100.json')
    const exported = JSON.parse(await readFile(await download.path(),'utf8'))
    assert.equal(exported.evidence_type,'public_simulation')
    assert.equal(exported.pass_95,null)
    assert.equal(exported.outcomes[3].complete,4685)
    assert.equal(exported.outcomes[3].sample_threshold,false)
    assert.equal(exported.outcomes[3].recovery_threshold,true)
    assert.equal(exported.outcomes[3].extra,24)
    await go('#campuses')
    await snap('school-comparison')
    await go('#source-review')
    await snap('school-sources')
    await page.locator('#read-second').focus()
    await page.keyboard.press('Space')
    assert.match(await page.locator('#source-name').innerText(),/Stanford/)
    await page.keyboard.press('Shift+Tab')
    await page.keyboard.press('Enter')
    assert.match(await page.locator('#source-name').innerText(),/Berkeley/)
    await page.locator('#extra-title').press('Enter')
    assert.equal(await page.locator('#measure-pages .source-entry:visible').count(),7)
    await choice('first','umich.edu')
    await choice('second','uchicago.edu')
    assert.equal(await page.locator('.start-mark').count(),1)
    await page.locator('#read-first').click()
    await go('#source-review')
    await snap('school-michigan')
    const savingSchools = page.waitForEvent('download')
    await page.locator('#save-comparison').click()
    const filePair = await savingSchools
    assert.equal(filePair.suggestedFilename(),'comparison-umich.edu-uchicago.edu.json')
    const specific = JSON.parse(await readFile(await filePair.path(),'utf8'))
    const sourceData = await page.evaluate(()=>JSON.parse(document.getElementById('evidence').textContent).scope)
    assert.deepEqual(specific.schools,['umich.edu','uchicago.edu'].map(key=>sourceData.schools.find(s=>s.id===key)))
    assert.deepEqual(specific.required_scenarios,sourceData.scenarios)
    assert.equal(specific.status,'unverified')
    assert.equal(specific.pass_95,null)
    assert.equal(specific.directory,'recovery')
    assert.equal(specific.conditional_walk,null)
    assert.deepEqual(specific.review_cohort,{reviewed:115,schools:14,linked:110,multiple:5,
      current:22,historical:32,cohort:4,future:3,undated:54})
    assert.deepEqual(specific.request_review,sourceData.request_review)
    assert.deepEqual(specific.ranking,sourceData.ranking)
    assert.deepEqual(specific.directory_counts,sourceData.directory_counts)
    assert.equal(specific.directory_counts.current_count,null)
    assert.match(await page.textContent('#directory-note'),/110 of 115/)
    assert.match(await page.textContent('#directory-totals'),/4,327 of 4,332/)
    await page.locator('#try-usc').press('Enter')
    assert.equal(await page.inputValue('#first'),'usc.edu')
    assert.equal(await page.inputValue('#second'),'uchicago.edu')
    assert.equal(await page.evaluate(()=>document.activeElement.id),'transfer-title')
    await page.keyboard.press('Tab')
    assert.equal(await page.evaluate(()=>document.activeElement.dataset.uscWalk),'5')
    assert.equal(await page.locator('#program-choice option').count(),38)
    const architecture = sourceData.schools.find(s=>s.id==='usc.edu').programs.filter(p=>p.semester_check)
    const degree = key => architecture.find(p=>p.semester_check.degree===key).id
    assert.equal(await page.inputValue('#program-choice'),degree('BSA+IT'))
    assert.match(await page.innerText('#transfer-text'),/^No time to spare/)
    assert.match(await page.innerText('#transfer-study'),/12:50 pm/)
    assert.match(await page.innerText('#transfer-study'),/1:00 pm/)
    assert.equal(await page.locator('#transfer-study li').count(),8)
    assert.match(await page.innerText('.unit-study'),/All 8 semester totals match/)
    for (const width of [1280,390,320]) {
      await page.setViewportSize({width,height:width<600?844:900})
      for (const [duration,answer] of [[5,/5 minutes to spare/],[10,/No time to spare/],[15,/5 minutes short/]]) {
        const walk = page.locator('[data-usc-walk="'+duration+'"]')
        await walk.press(duration===10?'Space':'Enter')
        assert.equal(await walk.getAttribute('aria-pressed'),'true')
        assert.match(await page.innerText('#transfer-text'),answer)
      }
      await go('#transfer-study')
      await snap('usc-gap-'+width)
      await geometry(page)
      await page.locator('#transfer-study summary').press('Enter')
      assert.equal(await page.locator('#transfer-study li:visible').count(),8)
      assert.equal((await page.innerText('#transfer-study .unmatched')).split(', ').length,13)
      assert.match(await page.innerText('#transfer-study .unmatched'),/ARCH 105AL/)
      await geometry(page)
      await page.locator('#transfer-study summary').press('Space')
      await page.locator('.unit-study summary').press('Space')
      assert.equal(await page.locator('.sample-numbers a:visible').count(),8)
      assert.match(await page.innerText('.sample-numbers'),/470B/)
      await geometry(page)
      await page.locator('.unit-study summary').press('Enter')
    }
    await page.locator('.back-program').press('Space')
    assert.equal(await page.evaluate(()=>document.activeElement.id),'program-choice')
    const walking = page.waitForEvent('download')
    await page.locator('#save-comparison').click()
    const walkingRecord = JSON.parse(await readFile(await (await walking).path(),'utf8'))
    assert.deepEqual(walkingRecord.conditional_walk,{program:degree('BSA+IT'),assumed_minutes:15,
      displayed_minutes:10,remaining_minutes:-5,actual_transfer:null,enrollment_permission:null})
    assert.equal(walkingRecord.pass_95,null)
    for (const key of ['BSAS','BArch']) {
      await choice('program-choice',degree(key))
      assert.equal(await page.locator('#transfer-study').count(),0)
      assert.equal(await page.locator('.unit-study tbody tr').count(),key==='BSAS'?4:5)
      assert.match(await page.innerText('.unit-study p.discrepancy'),key==='BSAS'?/14 units/:/15 units/)
      assert.equal(await page.locator('.unit-study td.range').count(),key==='BSAS'?0:1)
      await geometry(page)
    }
    await go('.unit-study')
    await snap('usc-credits-320')
    await page.setViewportSize({width:1280,height:900})
    await page.locator('#program-choice').selectOption({label:'Dance (BFA)'})
    assert.equal(await page.locator('#semester-review:visible').count(),0)
    assert.equal(await page.locator('#program-evidence li').count(),8)
    assert.match(await page.innerText('#program-evidence'),/Year 4 spring · DANC 485/)
    await go('#program-review')
    await snap('dance')
    await page.setViewportSize({width:320,height:844})
    await go('#program-review')
    await snap('dance-320')
    await geometry(page)
    await page.locator('#program-title').press('Space')
    assert.equal(await page.locator('#program-choice:visible').count(),0)
    await choice('second','usc.edu')
    await page.locator('#try-usc').press('Space')
    assert.equal(await page.evaluate(()=>document.activeElement.id),'transfer-title')
    assert.equal(await page.inputValue('#second'),'usc.edu')
    assert.equal(await page.inputValue('#first'),'uchicago.edu')
    assert.equal(await page.inputValue('#program-choice'),degree('BSA+IT'))
    assert.match(await page.innerText('#transfer-text'),/^No time to spare/)
    await choice('first','usc.edu')
    await page.setViewportSize({width:1280,height:900})
    await choice('first','umich.edu')
    assert.equal(specific.schools[1].last,null)
    assert.equal(specific.schools[0].pages.filter(x=>x.notes.length===2).length,1)
    await choice('first','uchicago.edu')
    assert.equal(await page.inputValue('#second'),'umich.edu')
    await choice('first','berkeley.edu')
    await choice('second','stanford.edu')
    await page.locator('#read-first').click()
    const widths = [1440,1280,1091,1090,1024,891,890,768,721,720,550,530,430,390,375,360,320]
    await preset('highlight')
    for (const width of widths) {
      await page.setViewportSize({width,height:width < 600 ? 844 : 940})
      await week('compact',100,40)
      await go('#top')
      if (width === 390) await snap('mobile')
      await week('spread',50,54)
      if (width === 390 || width === 320) {
        await go('.week')
        await snap('week-' + width)
        await go('#closures')
        await snap('closures-' + width)
        await go('.brief')
        await snap('results-' + width)
        await go('#campuses')
        await snap('schools-' + width)
        await go('#source-review')
        await snap('sources-' + width)
        await page.locator('#extra-title').press('Enter')
        await geometry(page)
        await page.locator('#extra-title').press('Space')
      }
    }
    await page.setViewportSize({width:390,height:844})
    await choice('first','unc.edu')
    await choice('second','uchicago.edu')
    await geometry(page)
    await page.locator('.compare-box summary').click()
    await page.locator('#method summary').click()
    assert.equal(await page.locator('details[open]').count(),2)
    await geometry(page)
    await go('#campus-statistics')
    await snap('school-counts')
    await page.setViewportSize({width:1280,height:900})
    await go('#method')
    await snap('methods')
    const studyFile = page.waitForEvent('download')
    await page.locator('#save-rights').press('Enter')
    const companion = await studyFile
    assert.equal(companion.suggestedFilename(),'WFLA-full-schedules.html')
    const other = join(solo,companion.suggestedFilename())
    await companion.saveAs(other)
    const official = await readFile(resolve(__dirname,'../../showcase/rights/index.html'),'utf8')
    assert.equal(await readFile(other,'utf8'),official.replaceAll('\r\n','\n'))
    const viewer = await ctx.newPage()
    viewer.on('pageerror',e=>errors.push(e.message))
    viewer.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,200))})
    await viewer.goto(pathToFileURL(other).href)
    assert.equal(await viewer.innerText('#before'),'72')
    assert.equal(await viewer.innerText('#lost'),'32')
    assert.equal(await viewer.locator('#school option').count(),41)
    await viewer.close()
    const penn = 'upenn.edu/p/8e6ab95e5c4479d2323f'
    const cmu = 'cmu.edu/p/5a4435a0c2ffdef50cde'
    const cornell = 'cornell.edu/p/9a4e5b1fdf4e4565b2fc'
    await choice('second','upenn.edu')
    for (const width of [1280,768,390,320]) {
      await page.setViewportSize({width,height:width<600?844:990})
      await choice('period','latest')
      await choice('find-program',penn)
      await go('#directory')
      await snap('directory-'+width)
      await page.locator('#inspect').press('Space')
      assert.equal(await page.inputValue('#second'),'upenn.edu')
      assert.equal(await page.evaluate(()=>document.activeElement.id),'program-choice')
      assert.match(await page.innerText('#program-evidence'),/34 course units/)
      assert.equal(await page.locator('.review-terms tbody tr').count(),4)
      await geometry(page)
      await go('#school-evidence')
      await snap('penn-'+width)
      await page.locator('#program-evidence .back-program').press('Enter')
      assert.equal(await page.evaluate(()=>document.activeElement.id),'period')
      await choice('period','historical')
      await choice('find-program',cmu)
      await page.locator('#inspect').press('Enter')
      assert.equal(await page.inputValue('#first'),'cmu.edu')
      assert.match(await page.innerText('.review-terms'),/36-402/)
      assert.match(await page.innerText('.credited-link'),/2008-10/)
      assert.equal(await page.locator('.review-terms tbody td').count(),8)
      await geometry(page)
      await go('#school-evidence')
      await snap('history-'+width)
      await choice('period','missing')
      await choice('find-program',cornell)
      await page.locator('#inspect').click()
      assert.match(await page.textContent('.uncredited'),/Graduate/)
      assert.equal(await page.locator('.credited-link,.review-terms').count(),0)
      await geometry(page)
      await go('.companion')
      await snap('companion-'+width)
    }
    await page.setViewportSize({width:1280,height:900})
    const campuses = await verifySchools(page)
    const atlas = await verifySourceAtlas(page)
    const periods = await verifyPeriods(page)
    const events = await verifyAllCases(page)
    const touch = await touchStudy(browser,file,output,outside,errors)
    assert.deepEqual(errors,[])
    assert.deepEqual(outside,[])
    const summary = {events,campuses,atlas,periods,touch,companion:companion.suggestedFilename(),
      widths,browser:browser.version(),networkRequests:outside.length,errors}
    await writeFile(join(output,'browser-summary.json'),JSON.stringify(summary,null,2)+'\n')
    console.log(JSON.stringify(summary))
  } finally {
    await browser.close()
  }
}
main().catch(e => {console.error(e);process.exitCode=1})
