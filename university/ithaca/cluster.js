"use strict";
// Every incidence remains in process memory. No network or filesystem output.
// The Python parent checks the complete assignment against the original baskets.
const fs = require("node:fs");
const { performance } = require("node:perf_hooks");

function demand(ok) {
  if (!ok) throw new Error("Rejected projection");
}

function generator(seed) {
  let state = seed >>> 0;
  return n => {
    state ^= state << 13;
    state ^= state >>> 17;
    state ^= state << 5;
    return Math.floor((state >>> 0) * n / 4294967296);
  };
}

function less(a,b) {
  for(let i=0;i<a.length;i++) if(a[i]!==b[i])return a[i]<b[i];
  return false;
}

// Build the intersection graph from dense anonymous basket positions. Keep
// the list of common basket positions for each edge to prevent double counts.
function geometry(n,baskets,order) {
  const code = (x,y) => Math.min(x,y)*n + Math.max(x,y);
  const edges=new Map(), enroll=new Int32Array(n);
  for(let i=0;i<baskets.length;i++) {
    const row=baskets[i];
    demand(row.length>0 && new Set(row).size===row.length);
    for(let j=0;j<row.length;j++) {
      const v=row[j];
      demand(Number.isInteger(v)&&v>=0&&v<n);
      enroll[v]++;
      for(let h=0;h<j;h++){
        const id=code(v,row[h]);
        let r=edges.get(id);
        if(!r){r=[];edges.set(id,r);}
        r.push(i);
      }
    }
  }
  const degree=new Int32Array(n),live=new Uint8Array(n).fill(1);
  for(const v of order) {
    demand(Number.isInteger(v)&&live[v]===1);
    live[v]=0;
  }
  const m=edges.size, people=baskets.length;
  let incidence=0;
  for(const [id,row] of edges) {
    degree[Math.floor(id/n)]++;degree[id%n]++;incidence+=row.length;
  }
  const start=new Int32Array(n+1);
  for(let i=0;i<n;i++){ start[i+1]=start[i]+degree[i];demand(enroll[i]>0); }
  const ptr=start.slice(),to=new Int32Array(2*m),count=new Int32Array(2*m);
  const pos=new Int32Array(2*m), members=new Int32Array(incidence);
  let off=0, pairs=0;
  for(const [id,row] of edges) {
    const s=Math.floor(id/n),t=id%n,a=ptr[s]++,b=ptr[t]++;
    to[a]=t;to[b]=s;
    pos[a]=pos[b]=off;count[a]=count[b]=row.length;
    members.set(row,off);off+=row.length;
    pairs+=live[s]*live[t];
  }
  edges.clear();
  const active=[];
  for(let v=0;v<n;v++) if(live[v]) active.push(v);
  const rank=new Int32Array(n);
  for(const v of active)for(let i=start[v];i<start[v+1];i++)rank[v]+=live[to[i]];
  return { n,m,people,incidence,enroll,active,live,degree,rank,order,start,to,count,pos,members,pairs };
}

// Palette-limited DSATUR and degree proposals are supplied by Python. A full
// scan defines the reference and verifies every retained checkpoint from scratch.
function evaluate(G, colors, k) {
  const { n, people, enroll, start, to, count, pos, members }=G;
  const hits=new Uint8Array(people), fill=new Int32Array(k);
  let nBad=0, weighted=0, edges=0;
  for(let v=0;v<n;v++) {
    const t=colors[v];
    demand(Number.isInteger(t)&&t>=0&&t<k);
    fill[t]+=enroll[v];
    for(let j=start[v];j<start[v+1];j++)if(v<to[j]&&t===colors[to[j]]) {
      edges++;weighted+=count[j];
      for(let s=pos[j],end=s+count[j];s<end;s++) {
        const p=members[s];
        if(!hits[p]){hits[p]=1;nBad++;}
      }
    }
  }
  let peak=0,sum=0;
  for(const x of fill){peak=Math.max(peak,x);sum+=x*x;}
  return [nBad,weighted,edges,peak,sum];
}

function extend(G, assignment, k) {
  const {n, active, start, to, enroll, order}=G;
  const fill=new Int32Array(k), result=new Int16Array(n).fill(-1);
  for(const v of active) {
    const t=assignment[v];demand(t>=0&&t<k);
    fill[t]+=enroll[v];result[v]=t;
  }
  for(let h=order.length-1;h>=0;h--){
    const v=order[h];
    let deny=0;
    for(let j=start[v];j<start[v+1];j++) {
      const x=result[to[j]];
      if(x>=0)deny|=(1<<x);
    }
    let best=-1;
    for(let c=0;c<k;c++)if(!(deny&(1<<c))&&(best<0||fill[c]<fill[best]))best=c;
    demand(best>=0);result[v]=best;fill[best]+=enroll[v];
  }
  return result;
}

function mix(G,k,rng,parents) {
  // Remove already inherited vertices from both partitions after each pick.
  // A conflict inside a parent class is repaired by leaving one member unplaced.
  const child=new Int16Array(G.n).fill(-1);
  const {active,start,to}=G;
  const groups=parents.map(()=>Array.from({length:k},()=>[]));
  const sizes=parents.map(()=>new Int32Array(k));
  for(const v of active)for(let a=0;a<2;a++){
    const t=parents[a][v];sizes[a][t]++;groups[a][t].push(v);
  }
  const begin=rng(2);
  for(let t=0;t<k;t++){
    const i=(t+begin)%2;
    let which=-1,high=0,ties=0;
    for(let c=0;c<k;c++){
      const weight=sizes[i][c];if(weight<=0)continue;
      if(weight>high){which=c;high=weight;ties=1;}
      else if(weight===high&&rng(++ties)===0)which=c;
    }
    if(which<0)break;
    const row=groups[i][which];
    for(const v of row)if(child[v]<0){
      let legal=true;
      for(let j=start[v];j<start[v+1];j++)if(child[to[j]]===t){legal=false;break;}
      if(!legal)continue;
      child[v]=t;
      sizes[i][parents[i][v]]--;
      sizes[1-i][parents[1-i][v]]--;
    }
    sizes[i][which]=0;
  }
  return child;
}

// Complete a partial partition. Degree order has random noise. The saturation
// version selects a vertex with the most distinct unavailable colors first.
function seedColors(G,c,k,rng,saturate) {
  const {n,active,rank,start,to,count,live}=G;
  const unplaced=active.filter(v=>c[v]<0);
  const sums=new Int32Array(k), countColor=new Int32Array(k), seen=new Int32Array(n);
  const saturation=new Uint8Array(n), noise=new Int32Array(n);
  const bump=(v,t)=>{
    const m=1<<t;
    for(let j=start[v];j<start[v+1];j++) {
      const w=to[j];
      if(live[w]&&c[w]<0&&!(seen[w]&m)){seen[w]|=m;saturation[w]++;}
    }
  };
  for(const v of unplaced)noise[v]=Math.floor(rank[v]*(3+rng(6)))+rng(48);
  if(saturate) { for(const v of active)if(c[v]>=0)bump(v,c[v]); }
  else unplaced.sort((a,b)=>noise[a]-noise[b]||a-b);
  let mode=rng(3);
  for(let i=unplaced.length-1;i>=0;i--) {
    if(saturate) {
      let at=i, a=unplaced[i];
      for(let x=0;x<i;x++) {
        const b=unplaced[x];
        if(saturation[b]>saturation[a]||(saturation[b]===saturation[a]&&noise[b]>noise[a])){
          at=x;a=b;
        }
      }
      unplaced[at]=unplaced[i];unplaced[i]=a;
    }
    const v=unplaced[i];
    sums.fill(0);countColor.fill(0);
    for(let j=start[v];j<start[v+1];j++){
      const w=to[j], t=c[w];
      if(live[w]&&t>=0){sums[t]+=count[j];countColor[t]++;}
    }
    let low=Infinity, choice=-1, ties=0;
    for(let t=0;t<k;t++) {
      const score=mode===1 ? countColor[t] : sums[t];
      if(score<low){low=score;choice=t;ties=1;}
      else if(score===low&&mode!==2&&rng(++ties)===0)choice=t;
      if(low===0&&mode===2)break;
    }
    demand(choice>=0);c[v]=choice;
    if(saturate)bump(v,choice);
  }
  return c;
}

// The local walk can temporarily go uphill. It never replaces the best audited
// checkpoint with one that affects more distinct people. Pressure to avoid dense
// groups of clashes is explicit and separate from that retention rule.
function walk(G,k,initial,limit,mode,rng,expire) {
  const {n,people,active,live,start,to,count,pos,members}=G;
  const colors=Int16Array.from(initial);
  const hits=new Int32Array(people), byColor=new Int32Array(n*k);
  const pressure=new Int32Array(n*k), taboo=new Int32Array(n*k);
  const critical=new Int32Array(n), index=new Int32Array(n).fill(-1);
  let size=0, affected=0, weight=0, clashes=0;
  const mark=(j,amount)=>{
    for(let a=pos[j],z=a+count[j];a<z;a++){
      const i=members[a];
      if(!hits[i])affected++;
      hits[i]+=amount;
      if(!hits[i])affected--;
      demand(hits[i]>=0);
    }
  };
  const refresh=v=>{
    const at=index[v];
    if(byColor[v*k+colors[v]]>0) {
      if(at<0){index[v]=size;critical[size++]=v;}
    } else if(at>=0) {
      const tail=critical[--size];
      critical[at]=tail;index[tail]=at;index[v]=-1;
    }
  };
  const cost=j=>mode===0 ? 1 : mode===1 ? count[j] : 1+Math.min(count[j]-1,3);
  for(const v of active) {
    const a=colors[v];
    demand(a>=0&&a<k);
    for(let j=start[v];j<start[v+1];j++) {
      const w=to[j];if(!live[w])continue;
      const b=colors[w];
      byColor[v*k+b]++;pressure[v*k+b]+=cost(j);
      if(v<w&&a===b){mark(j,1);weight+=count[j];clashes++;}
    }
    refresh(v);
  }
  let leastEdges=clashes, best=colors.slice(), key=[affected,weight,clashes];
  let moves=0, flat=0, improvements=0, banned=0, elapsed=false;
  while(clashes>0&&moves<limit&&k>1){
    if(moves%256===0&&expire()){elapsed=true;break;}
    demand(size>0);
    let choice=-1, dest=-1, bestDiff=Infinity, ties=0;
    let candidateBanned=1;
    // The neighborhood changes one conflicting vertex to any other label.
    for(let p=0;p<size;p++){
      const v=critical[p], old=colors[v], base=v*k;
      const removed=pressure[base+old];
      for(let t=0;t<k;t++){
        if(t===old)continue;
        const d=pressure[base+t]-removed;
        const blocked=taboo[base+t]>moves && clashes+byColor[base+t]-byColor[base+old]>=leastEdges ? 1 : 0;
        if(blocked>candidateBanned)continue;
        if(blocked<candidateBanned||d<bestDiff){
          candidateBanned=blocked;choice=v;dest=t;bestDiff=d;ties=1;
        }
        else if(d===bestDiff && rng(++ties)===0){choice=v;dest=t;}
      }
    }
    demand(choice>=0&&dest>=0);
    const v=choice,a=colors[v],b=dest;
    // A longer tenure after a plateau dislodges persistent two-way exchanges.
    const prior=clashes;
    moves++;banned+=candidateBanned;
    taboo[v*k+a]=moves+1+rng(10)+Math.floor(3*clashes/5)+Math.min(40,Math.floor(flat/120));
    colors[v]=b;
    for(let j=start[v];j<start[v+1];j++){
      const w=to[j];if(!live[w])continue;
      byColor[w*k+a]--;byColor[w*k+b]++;
      const amount=cost(j);
      pressure[w*k+a]-=amount;pressure[w*k+b]+=amount;
      if(colors[w]===a){mark(j,-1);weight-=count[j];clashes--;}
      if(colors[w]===b){mark(j,1);weight+=count[j];clashes++;}
      if(colors[w]===a||colors[w]===b)refresh(w);
    }
    refresh(v);
    leastEdges=Math.min(leastEdges,clashes);
    if(prior===clashes)flat++;else flat=0;
    if(affected<key[0] || (affected===key[0] && (weight<key[1]||(weight===key[1]&&clashes<key[2])))){
      key=[affected,weight,clashes];best.set(colors);improvements++;
    }
  }
  return {best,key,moves,improvements,banned,elapsed};
}

function solve(input) {
  const {n,k,baskets,order,first,second,rngSeed,stepLimit,generationLimit,
         wallMilliseconds,replay}=input;
  demand(Number.isInteger(n) && n>=1 && n<=100000 && Number.isInteger(k) && k>=2 && k<=31);
  demand(first.length===n&&second.length===n&&Number.isInteger(rngSeed)&&rngSeed>0);
  demand(Number.isInteger(stepLimit)&&stepLimit>=2*n&&stepLimit<=1500000&&
         Number.isInteger(generationLimit)&&generationLimit>=0&&generationLimit<=160);
  const deadline=performance.now()+wallMilliseconds;
  const G=geometry(n,baskets,order),rng=generator(rngSeed);
  const controls=[first,second].map(a=>evaluate(G,a,k));
  const picked=less(controls[1],controls[0]) ? 1 : 0;
  let winner=Int16Array.from(picked?second:first),score=controls[picked],source=-1;
  const history=[], elites=[];
  let steps=2*n, reason="generations";
  function remember(a,performance) {
    if(elites.some(e=>!less(performance,e.score)&&!less(e.score,performance)))return;
    elites.push({colors:Int16Array.from(a),score:performance});
    elites.sort((x,y)=>less(x.score,y.score)?-1:less(y.score,x.score)?1:0);
    if(elites.length>12)elites.pop();
  }
  remember(first,controls[0]);remember(second,controls[1]);

  for(let g=0;g<generationLimit;g++) {
    if(!score[0]){reason="clear";break;}
    if(steps+n>stepLimit){reason="steps";break;}
    const hasReplay=replay!==null;
    if(hasReplay&&g>=replay.length){reason="wall";break;}
    if(!hasReplay&&performance.now()>=deadline){reason="wall";break;}
    let proposal,method;
    if(g<2){proposal=g===0?first:second;method=g===0?"saturation":"degree";}
    else if(g%5!==2&&elites.length>1) {
      const p=rng(Math.min(4,elites.length));
      let q=rng(elites.length-1);if(q>=p)q++;
      const a=mix(G,k,rng,[elites[p].colors,elites[q].colors]);
      proposal=seedColors(G,a,k,rng,g%2===0);
      method="partition";
    } else {
      const sat=g%2===0;
      proposal=seedColors(G,new Int16Array(n).fill(-1),k,rng,sat);
      method=sat?"seeded_saturation":"seeded_degree";
    }
    // Each generation is charged for a complete core seed and reinsertion,
    // even where a seed was already available from the controls.
    steps+=n;
    let budget=Math.min(stepLimit-steps,g<6?24000:g%7===0?95000:35500);
    const cutoff=hasReplay&&replay[g].wall;
    if(cutoff){demand(replay[g].moves<=budget);budget=replay[g].moves;}
    const mode=[0,2,0,1,0,2,0][g%7];
    const r=walk(G,k,proposal,budget,mode,rng,()=>!hasReplay&&performance.now()>=deadline);
    steps+=r.moves;
    const out=extend(G,r.best,k),current=evaluate(G,out,k);
    demand(r.key.every((x,i)=>x===current[i]));
    if(less(current,score)){score=current;winner=out;source=g;}
    remember(out,current);
    const wall=Boolean(cutoff||r.elapsed);
    history.push({method, mode, moves:r.moves, improved:r.improvements, override:r.banned,
                  score:current, wall});
    if(wall){reason="wall";break;}
  }
  if(!score[0])reason="clear";
  else if(steps===stepLimit&&reason!=="wall")reason="steps";
  demand(evaluate(G,winner,k).every((x,i)=>score[i]===x));
  return {assignment:Array.from(winner), trace:{
      controls, picked, score, source, history, steps, reason, core:G.active.length, peeled:G.order.length,
      core_edges:G.pairs, edges:G.m, pair_incidences:G.incidence, generation_limit:generationLimit,
      step_limit:stepLimit
  }};
}

if(require.main===module) {
  try {
    const input=JSON.parse(fs.readFileSync(0,"utf8"));
    const solution=solve(input);
    // Serialize before sampling the worker high-water mark.
    const raw=JSON.stringify(solution);
    const output=raw.slice(0,-1)+',"worker_mib":'+(process.resourceUsage().maxRSS/1024)+'}';
    process.stdout.write(output);
  } catch {
    process.exitCode=2;
  }
}
module.exports={generator,less,geometry,evaluate,extend,mix,seedColors,walk,solve};
