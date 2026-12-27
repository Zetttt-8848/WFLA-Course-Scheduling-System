'use strict'

// No browser dependency. Rebuild every view and compare its counts with the stored run.
const {test}=require('node:test')
const assert=require('node:assert/strict')
const {readFileSync}=require('node:fs')
const {resolve}=require('node:path')
const {makeModel}=require('./model.js')
const path=resolve(__dirname,'../../../showcase/illinois.html')
const raw=readFileSync(path,'utf8').match(/<script type="application\/json" id="records">([^<]+)<\/script>/)[1]
const data=JSON.parse(raw)
const m=makeModel(data)
test('every displayed block and every affected date are counted once per closure',()=>{
  assert.equal(data.pass_95,null)
  assert.equal(data.evidence,'public_simulation')
  assert.equal(data.buildings.length,41)
  assert.equal(data.rooms.length,309)
  assert.equal(data.blocks.length,3319)
  assert.equal(data.postings,13627)
  let total=0
  for(let i=0;i<data.blocks.length;i++){
    const spans=m.flattened(i)
    let n=0
    for(let j=0;j<spans.length;j++){
      const [d,a,b]=spans[j], iso=m.iso(d)
      assert.ok(iso>='2026-08-24' && iso<='2026-12-09' && iso!=='2026-09-07')
      assert.ok(iso<'2026-11-21'||iso>'2026-11-29')
      if(j && spans[j-1][0]===d) assert.ok(spans[j-1][2]<=a)
      n+=b-a
    }
    assert.equal(n,data.blocks[i].minutes)
    total+=n
  }
  assert.equal(total,5132410)
})
test('all selected policies, exports, groups, and competition examples reconcile',()=>{
  const cases=new Set()
  let incidents=0,contested=0
  for(const key of Object.keys(data.events)) {
    for(const mode of [0,1,2]){
      const view=m.describe(key,mode)
      const x=m.exportView(view)
      const latest=x.runs[2]
      for(const trial of x.runs) {
        assert.ok(trial.peak_mib>0)
        assert.equal(trial.timely,trial.peak_mib<=1024 && trial.delivery_seconds<=30 && trial.search_seconds<=10)
      }
      const placed=[], checked=[]
      assert.equal(x.pass_95,null)
      assert.equal(x.affected_blocks,view.records.length)
      assert.equal(x.version_3_assignments.length,x.affected_blocks)
      assert.ok(latest.independently_matched_bound && latest.timely)
      for(const route of view.routes) {
        const group=view.records.filter(row=>m.match(row,route.value,view,''))
        assert.equal(group.length,route.n)
        checked.push(...group.map(r=>r.i))
      }
      assert.equal(new Set(checked).size,x.affected_blocks)
      assert.equal(checked.length,x.affected_blocks)
      const ids=new Map(view.records.map(r=>[r.i,r]))
      for(const r of view.records){
        if(r.dest!==null) placed.push(r)
        if(r.cause==='joint_search'){
          contested++
          const c=m.blocked(r,view)
          assert.ok(c && c.end>c.start && r.eligible.includes(c.room))
          assert.ok(ids.has(c.i) && ids.get(c.i).dest===c.room)
          for(const id of [c.i,r.i])
            assert.ok(m.flattened(id).some(([d,a,b])=>d===c.day && a<=c.start && b>=c.end))
        }
      }
      const sum=f=>placed.reduce((n,r)=>n+f(r,data.blocks[r.i]),0)
      assert.equal(placed.length,latest.moved)
      assert.equal(sum((r,b)=>b.minutes),latest.kept_minutes)
      assert.equal(sum((r,b)=>b.ug),latest.kept_100_399_minutes)
      assert.equal(sum((r,b)=>Number(data.rooms[b.room].b!==data.rooms[r.dest].b)),latest.cross_building)
      assert.equal(sum((r,b)=>data.rooms[r.dest].capacity-data.rooms[b.room].capacity),latest.excess_places)
      if(key.startsWith('b') && mode===2 && !view.trial.count) incidents++
      cases.add(x.scenario+'-'+mode)
    }
  }
  assert.equal(cases.size,1053)
  assert.equal(contested,106)
  assert.equal(incidents,9)
})
test('a late exact count has no on-time credit, and a changed total is refused',()=>{
  const v=m.describe(data.default,2)
  assert.equal(v.place,'David Kinley Hall')
  assert.equal(v.lost,6)
  const missing=m.exportView(v).version_3_assignments.filter(r=>!r.replacement)
  assert.equal(missing.length,6)
  for(const row of missing){
    assert.equal(row.alternatives_checked.length,11)
    for(const c of row.alternatives_checked){
      assert.equal(c.reason,'prior_booking')
      assert.ok(c.occupied_by.courses.length)
      assert.ok(row.periods.some(p=>p.dates.includes(c.occupied_by.date)))
    }
  }
  assert.deepEqual(v.runs.map(x=>x[7]),[false,true,true])
  assert.deepEqual(v.runs.map(x=>x[4]),[8939,1053,1040])
  v.runs[2][2]++
  assert.throws(()=>m.describe(data.default,2),/do not match/)
})
