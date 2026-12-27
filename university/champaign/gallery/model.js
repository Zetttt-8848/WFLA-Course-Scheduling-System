'use strict'

// All information for a view comes from the three checked releases, never from a random replay.
function makeModel(data) {
  const {rooms, buildings, patterns, blocks, events} = data
  const policies = ['No moves', 'Same building', 'On campus']
  const first = Date.parse(data.first + 'T00:00:00Z')
  const longDate = new Intl.DateTimeFormat('en-US', {month:'short',day:'numeric',weekday:'short',timeZone:'UTC'})
  const shortDate = new Intl.DateTimeFormat('en-US', {month:'short',day:'numeric',timeZone:'UTC'})
  const roomName = n => buildings[rooms[n].b] + ' ' + rooms[n].number
  const campusRoom = n => roomName(n) + ' · ' + (rooms[n].capacity || 'Unknown size')
  const textClock = n => String(Math.floor(n / 60)).padStart(2, '0') + ':' + String(n % 60).padStart(2, '0')
  const time = (a,b) => textClock(a) + '–' + textClock(b)
  const when = (i,short=false) => (short ? shortDate : longDate).format(first + i*86400000)
  const iso = i => new Date(first + i*86400000).toISOString().slice(0,10)
  const code = i => 'B' + String(i+1).padStart(4,'0')
  const held = Object.fromEntries(Object.keys(events).map(id => [id,[]]))
  blocks.forEach((b,i) => {
    for (const key of ['all','r'+b.room,'b'+rooms[b.room].b]) held[key].push(i)
  })
  const windows = n => patterns[blocks[n].slot]
  const flattened = n => windows(n).flatMap(([a,b,ds])=>ds.map(d=>[d,a,b]))
    .sort((u,v)=>u[0]-v[0] || u[1]-v[1])

  function clash(i,j) {
    for (const [from,to,days] of windows(i)) {
      for (const [start,end,dates] of windows(j)) {
        const a = Math.max(from,start), b = Math.min(to,end)
        if (a >= b) continue
        const day = days.find(d=>dates.includes(d))
        if (day !== undefined) return {day,start:a,end:b}
      }
    }
    return null
  }

  function describe(key,mode) {
    const source = Number(key.slice(1)), scope = key[0]
    const place = scope==='r' ? roomName(source) : scope==='b' ? buildings[source] : 'All teaching sites'
    const trial = events[key], runs = trial.runs[mode]
    const [moved,ug,kept] = runs[2]
    const byRoom = new Map(), counts = new Map()
    const records = held[key].map(i=>{
      const b = blocks[i]
      let dest = null
      if (scope==='r' && mode) dest = b.moves[mode-1]
      if (scope==='b' && mode===2) dest = b.moves[2]
      let eligible = []
      if (scope==='r' && mode) eligible = mode===1 ? b.choices.filter(t=>rooms[t].b===rooms[b.room].b) : b.choices
      if (scope==='b' && mode===2) eligible = b.choices.filter(t=>rooms[t].b!==source)
      let cause = ''
      if (dest !== null) {
        if (!eligible.includes(dest)) throw new Error('Room outside the selected policy')
        if (!byRoom.has(dest)) byRoom.set(dest,[])
        byRoom.get(dest).push(i)
        const campus = rooms[dest].b
        counts.set(campus,(counts.get(campus)||0)+1)
      } else if (!mode) cause = 'no_action'
      else if (scope==='a') cause = 'all_closed'
      else if (scope==='b' && mode===1) cause = 'origin_closed'
      else cause = eligible.length ? 'joint_search' : b.reason
      return {i,dest,eligible,cause}
    })
    const total = records.reduce((acc,r)=>acc+(r.dest===null?0:blocks[r.i].minutes),0)
    const unsupported = records.filter(r=>r.dest===null)
    if (records.length!==trial.count || trial.count-unsupported.length!==moved || total!==kept)
      throw new Error('Room count or minutes do not match the registered report')

    const rank = [...counts].sort((a,b)=>b[1]-a[1] || a[0]-b[0])
    const lead = rank.length>4 ? rank.slice(0,3) : rank
    const trailing = rank.slice(lead.length)
    const routes = lead.map(([id,n])=>({value:'d'+id,label:buildings[id],n}))
    if (trailing.length) routes.push({value:'more',label:trailing.length+' other buildings',
      n:trailing.reduce((n,[,v])=>n+v,0)})
    if (unsupported.length) routes.push({value:'lost',label:mode?'Without a room':'No replacement',
      n:unsupported.length})
    return {key,scope,source,place,trial,mode,runs,moved,ug,kept,records,byRoom,rank,routes,
      lost:unsupported.length,grouped:new Set(trailing.map(e=>e[0]))}
  }

  function blocked(row,view) {
    if (row.cause !== 'joint_search') return null
    for (const room of row.eligible) {
      for (const i of view.byRoom.get(room)||[]) {
        const point = clash(row.i,i)
        if (point) return {room,i,...point}
      }
    }
    throw new Error('No overlap found for the contested option')
  }

  // One verifiable overlap per otherwise suitable destination. Readers can
  // distinguish a pre-existing reservation from a competing proposed move.
  function denials(row,view) {
    if (row.dest!==null || !view.mode || view.scope==='a' || (view.scope==='b' && view.mode===1)) return []
    const source=blocks[row.i].room, origin=rooms[source], denials=[]
    if (!origin.kind || !origin.capacity) return []
    for (const [index,room] of rooms.entries()) {
      if (source===index || !room.capacity || room.capacity<origin.capacity || room.kind!==origin.kind) continue
      if (view.scope==='b' && room.b===origin.b || view.mode===1 && room.b!==origin.b) continue
      if (room.uncertain) {
        denials.push({room:index,reason:'dates_unknown'})
        continue
      }
      const moved=row.eligible.includes(index)
      const occupied=moved?(view.byRoom.get(index)||[]):held['r'+index]
      let item=null
      for (const j of occupied) {
        const hit=clash(row.i,j)
        if (hit) {
          item={room:index,reason:moved?'another_move':'prior_booking',i:j,...hit}
          break
        }
      }
      if (!item) throw new Error('Listed alternative has no blocking record')
      denials.push(item)
    }
    return denials
  }

  function match(row,kind,view,q) {
    const b = blocks[row.i]
    if (kind==='lost' && row.dest!==null || kind==='moved' && row.dest===null) return false
    if (kind==='more' && (row.dest===null || !view.grouped.has(rooms[row.dest].b))) return false
    if (kind.startsWith('d') && (row.dest===null || rooms[row.dest].b!==Number(kind.slice(1)))) return false
    if (kind.startsWith('why-') && row.cause!==kind.slice(4)) return false
    if (!q) return true
    return [code(row.i), ...b.labels, roomName(b.room), row.dest===null?'':roomName(row.dest)]
      .join(' ').toLowerCase().replace(/\s+/g,'').includes(q)
  }

  function exportView(view) {
    const {trial,mode,records,runs,key} = view
    return {term:data.term, evidence_type:data.evidence, pass_95:null, unit:'room bookings',
      scope:'Observed dates and times only. No authorization, students or enrollment outcomes.',
      scenario:trial.key, policy:policies[mode], inputs:data.source_digest,
      limits:{search_seconds:data.search_limit, delivery_seconds:data.total_limit,
        peak_mib:data.memory_limit_mib},
      release_digests:data.studies, affected_blocks:trial.count, unknown_rows:trial.pending,
      affected_minutes:trial.minutes, affected_100_399_minutes:trial.ug, runs:runs.map((a,i)=>({
        version:i+1, moved:a[0], kept_100_399_minutes:a[1], kept_minutes:a[2], cross_building:a[3],
        excess_places:a[4], search_seconds:a[5], delivery_seconds:a[6], timely:a[7],
        solver_status:a[8], independently_matched_bound:a[9], peak_mib:a[10]})),
      version_3_assignments:records.map(row=>{
        const b = blocks[row.i], c = blocked(row,view)
        return {block:code(row.i), courses:b.labels, original:roomName(b.room),
          replacement:row.dest===null?null:roomName(row.dest), eligible_in_isolation:row.eligible.length,
          room_type:rooms[b.room].kind, original_size:rooms[b.room].capacity,
          replacement_size:row.dest===null?null:rooms[row.dest].capacity,
          minutes:b.minutes, minutes_100_399:b.ug, reason_if_missing:row.cause||null,
          alternatives_checked:denials(row,view).map(z=>({room:roomName(z.room),reason:z.reason,
            occupied_by:z.i===undefined?null:{block:code(z.i),courses:blocks[z.i].labels,
              date:iso(z.day),interval:time(z.start,z.end)}})),
          example_conflict:c ? {room:roomName(c.room),other:code(c.i),date:iso(c.day),interval:time(c.start,c.end)} : null,
          periods:windows(row.i).map(([a,z,d])=>({time:time(a,z), dates:d.map(iso)}))}
      })}
  }
  return {describe,match,code,clash,blocked,denials,windows,flattened,exportView,when,time,iso,
    policies,campusRoom,roomName}
}

if (typeof module !== 'undefined' && module.exports) module.exports = {makeModel}
