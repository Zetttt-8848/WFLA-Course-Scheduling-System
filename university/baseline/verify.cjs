const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
process.chdir(process.argv[2] || 'output/legacy');
const engine=fs.readFileSync(path.join(__dirname,'explorer.html'),'utf8').split('<script id="solver">')[1].split('</script>')[0];
const {catalog,choose,core}=new Function(engine+';return {catalog,choose,core}')();
const {detail,benchmark}=JSON.parse(fs.readFileSync("payload.json","utf8"));
for(const b of benchmark){
 const n=b.fields.length,pool=catalog(detail,b.id), rows=fs.readFileSync('experiment/cases_'+b.id+'_'+n+'.csv','utf8').trim().split(/\r?\n/).slice(1);
 assert.deepEqual(b.fields.map(f=>pool.subjects[f].length),b.pool);
 let success=0,base=0;
 for(const line of rows){
   const r=line.split(','), picks=r.slice(0,n), outcome=choose(pool,picks,1);
   assert.equal(Number(!outcome.baseline),+r[n],line);base+=!outcome.baseline;
   assert.equal(outcome.results.length,+r[n+1],line);success+=outcome.results.length;
   assert.equal(outcome.results[0]?.map(b=>b.ref).join(' ')||'',r[n+2],line);
 }
 assert.deepEqual([rows.length,base,success],[b.cases,b.baseline,b.success]);
 console.log(b.id,n,rows.length,base,success,'exact CSV match');
}
