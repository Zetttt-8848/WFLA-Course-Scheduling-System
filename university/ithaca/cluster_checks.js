"use strict";
const assert=require("node:assert/strict");
const {solve,geometry,evaluate,seedColors,mix,walk,generator,extend} = require("./cluster.js");

function direct(baskets,c,k){
  const edges=new Set(),slots=Array(k).fill(0);
  let affected=0,weighted=0;
  for(const row of baskets) {
    const here=row.map(x=>c[x]);
    if(new Set(here).size<row.length)affected++;
    for(const a of row) {
      assert.ok(c[a]>=0&&c[a]<k);
      slots[c[a]]++;
      for(const b of row)if(a<b&&c[a]===c[b]){weighted++;edges.add(a+"-"+b);}
    }
  }
  return [affected,weighted,edges.size,Math.max(...slots),slots.reduce((s,n)=>s+n*n,0)];
}

// The direct count knows nothing about CSR, conflict counters or tabu state.
for(let mask=0;mask<1024;mask++) {
  const n=5,baskets=[[0],[1],[2],[3],[4]];
  let bit=0;
  for(let i=0;i<5;i++)for(let j=0;j<i;j++)if(mask&(1<<bit++))baskets.push([i,j]);
  const G=geometry(n,baskets,[]);
  const rng=generator(260904+mask);
  const k=2+mask%2;
  const controls=[];
  let exact=Infinity;
  for(let word=0;word<k**n;word++) {
    const c=Array.from({length:n},(_,i)=>Math.floor(word/k**i)%k);
    const observed=direct(baskets,c,k);
    assert.deepEqual(evaluate(G,c,k),observed);
    exact=Math.min(exact,observed[0]);
    if(word===0||word===1)controls.push(c);
  }
  for(let mode=0;mode<3;mode++){
    const crossed=mix(G,k,rng,controls);
    const initial=seedColors(G,crossed,k,rng,mode===1);
    const check=walk(G,k,initial,50,mode,rng,()=>false);
    const v=direct(baskets,check.best,k);
    assert.ok(v[0]>=exact&&v[0]<=direct(baskets,initial,k)[0]);
    assert.deepEqual(check.key,v.slice(0,3));
  }
  const input={n,baskets,k,order:[],first:controls[0],second:controls[1],
      rngSeed:260904,stepLimit:110,generationLimit:4,wallMilliseconds:1e9,replay:null};
  const r=solve(input);
  const score=direct(baskets,r.assignment,k);
  assert.deepEqual(score,r.trace.score);
  assert.ok(score[0]>=exact&&score[0]<=Math.min(...r.trace.controls.map(a=>a[0])));
  assert.deepEqual(solve({...input,replay:r.trace.history}),r);
}

// Repeated overlap, several collisions carried by one person, and isolated nodes.
for(let t=0;t<125;t++) {
  const rng=generator(11+t),n=9+rng(40),k=2+rng(7);
  const baskets=Array.from({length:n},(_,i)=>[i]);
  for(let j=0;j<2*n;j++) {
    const row=new Set();const count=2+rng(7);
    while(row.size<count)row.add(rng(n));
    baskets.push([...row]);
    if(j%4===0)baskets.push([...row].reverse());
  }
  const G=geometry(n,baskets,[]);
  const initial=Int16Array.from({length:n},()=>rng(k));
  const r=walk(G,k,initial,160,t%3,rng,()=>false);
  assert.deepEqual(r.key,direct(baskets,r.best,k).slice(0,3));
  const early=walk(G,k,initial,260,t%3,rng,()=>true);
  assert.equal(early.moves,0);
  assert.deepEqual(early.key,direct(baskets,initial,k).slice(0,3));
}
const near=geometry(32,[...Array.from({length:30},(_,i)=>[31,i]),[30]],[31,30]);
const out=extend(near,Array.from({length:32},(_,i)=>i%31),31);
assert.equal(out[31],30);
assert.throws(()=>geometry(2,[[0,1,1]],[]));
assert.throws(()=>geometry(2,[[0,1]],[0,0]));
assert.throws(()=>geometry(2,[[0,2]],[]));
console.log("1024 simple graphs, 125 repeated-basket cases, 31 slots and invalid inputs");
