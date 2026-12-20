import fs from 'node:fs/promises';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const read=async path=>JSON.parse(await fs.readFile(path+'.json','utf8'));
const {schools,detail,benchmark}=await read('payload'), plus=await read('plus_notes');
const wb=Workbook.create();
const tabs=['调研总览','逐校对照','专业与年级','分年统计','周课时段','学科统计','日常分布','按课号分层','班次明细','组合检验','方法与口径'];
const [main,calendar,majors,yearly,blocks,subjects,patterns,levels,classes,model,methods]=tabs.map(n=>wb.worksheets.add(n));
const navy='#15334C',blue='#165F99',muted='#50647A',dark='#19314A',tint='#EEF4F7',green='#00695F',gold='#914808';
const letter=i=>String.fromCharCode(65+i);
const unique=items=>[...new Set(items)];
const clock=t=>t?(+t.slice(0,2)*60 + +t.slice(3))/1440:null;
const dt=t=>t?(Date.parse(t+'T00:00:00Z')/86400000+25569):null;
const title=(s,r,t)=>{let c=s.getRange('A'+r);c.values=[[t]];c.format.font={name:'Arial',size:15,bold:true,color:navy};c.format.rowHeight=28};
const font=(size=10,color=dark,bold=false)=>({name:'Arial',color,bold,size});
const rng=(s,r,c,h,w)=>s.getRangeByIndexes(r-1,c,h,w);
const fmt=(s,a,f)=>s.getRange(a).setNumberFormat(f);
const textlen=v=>[...String(v??'')].reduce((a,b)=>a+(/[\x00-\xff]/.test(b)?(b===' '?4.6:7.5):14.5),0);
function init(s,widths,n,tab){
  s.showGridLines=false;if(tab)s.tabColor=tab;
  let table=rng(s,1,0,n,widths.length);
  table.format.font=font();table.format.verticalAlignment='center';table.format.rowHeight=20;
  widths.forEach((w,j)=>rng(s,1,j,n,1).format.columnWidthPx=w);
}
function header(r){
 r.format.fill=navy;r.format.font=font(10,'#FFFFFF',true);
 r.format.horizontalAlignment='center';r.format.verticalAlignment='center';
 r.format.rowHeight=25;r.format.borders={insideVertical:{style:'thin',color:'#FFFFFF'}};
}
const specs=[];
function grid(s,id,columns,widths,rows,{lock=2,links=[],wrap=[],numbers={},tall=19,tab=null}={}){
 const n=rows.length+1,cols=columns.length;
 if(widths.length!==cols || rows.some(r=>r.length!==cols))throw Error(id+' shape');
 init(s,widths,n,tab);
 const range='A1:'+letter(cols-1)+n;
 const idx=links.map(l=>l[0]);
 rng(s,1,0,n,cols).values=[columns,...rows.map(row=>row.map((x,j)=>idx.includes(j)?null:(x??null)))];
 const tbl=s.tables.add(range,true,id);tbl.style='TableStyleLight1';tbl.showFilterButton=true;tbl.showBandedRows=false;
 const region=rng(s,2,0,n-1,cols);region.format.rowHeight=tall;
 header(rng(s,1,0,1,cols));
 if(rows.length<500)for(let i=3;i<=n;i+=2)rng(s,i,0,1,cols).format.fill='#F1F6F9';
 else tbl.showBandedRows=true;
 for(let j of wrap)rng(s,2,j,n-1,1).format.wrapText=true;
 if(wrap.length)rows.forEach((row,i)=>{
  let lines=Math.max(...wrap.map(j=>Math.max(1,Math.ceil(textlen(row[j])/(widths[j]-22)))));
  if(lines>1)rng(s,i+2,0,1,cols).format.rowHeight=lines*16+6;
 });
 for(let [j,label] of links){
  const x=rng(s,2,j,n-1,1);x.format.font=font(10,blue);x.format.horizontalAlignment='center';
  x.formulas=rows.map(row=>[row[j]?'=HYPERLINK("'+row[j].replaceAll('"','""')+'","'+label+'")':null]);
 }
 for(let [k,f] of Object.entries(numbers))rng(s,2,+k,n-1,1).setNumberFormat(f);
 s.freezePanes.freezeRows(1); if(lock)s.freezePanes.freezeColumns(lock);
 specs.push({name:s.name,n,cols,links:links.map(x=>x[0])});
 return n;
}
function fill(s,col,n,fn){s.getRange(col+'2:'+col+n).formulas=Array.from({length:n-1},(_,j)=>[fn(j+2)]);}
const cname=id=>schools[id-1].cn;
const short=id=>({15:'康奈尔',39:'UIUC',32:'纽约大学',41:'维克森林'})[id];
const byId=(id,arr)=>arr.filter(r=>r.id===id);
const listMaj=schools.flatMap(s=>s.majors.map(m=>[s.rank,s.cn,m.name,...m.years,null,m.edition,m.other,m.url,m.extra_url,m.third_url,m.field]));
const listB=schools.flatMap(s=>s.blocks.slice().sort((a,b)=>a.kind.localeCompare(b.kind)).map(b=>[s.rank,s.cn,b.kind==='standard'?'模板':'班次',b.days,clock(b.start),clock(b.end),null,b.label,b.term,b.url]));
const listCal=schools.map(s=>[s.rank,s.cn,s.system==='quarter'?'学季类':'学期制',dt(s.calendar.first),dt(s.calendar.last),null,null,null,null,s.calendar.note,s.calendar.url,s.calendar.extra_url,s.en,s.calendar.term]);
const nCal=grid(calendar,'InstitutionCalendar',['排名','学校','学制','首次上课','末次上课','班次时段','模板时段','专业路径','四年均有线索','日历口径与例外','校历来源','校历补充','学校英文名','学段原名'],
 [73,226,93,112,112,96,96,96,128,344,105,103,320,155],listCal,{wrap:[1,9,12,13],numbers:{3:'yyyy-mm-dd',4:'yyyy-mm-dd'},links:[[10,'查校历 ↗'],[11,'补充 ↗']],tall:27,tab:'#467390'});
const nMaj=grid(majors,'DegreePaths',['排名','学校','本科专业与路径','大一','大二','大三','大四','有线索年数','版本或适用范围','选课条件与解读','一手资料','补充资料','附加资料','专业方向'],
 [73,205,245,224,224,224,224,115,169,350,109,109,109,128],listMaj,{wrap:[1,2,3,4,5,6,8,9],links:[[10,'培养资料 ↗'],[11,'补充 ↗'],[12,'补充 ↗']],tall:33,tab:'#467390'});
fill(majors,'H',nMaj,i=>'=COUNTA(D'+i+':G'+i+')');
const nBlo=grid(blocks,'MeetingExamples',['排名','学校','记录类型','星期代码','上课','下课','单次分钟','班次或模板的适用条件','学期或版本','校方来源'],
 [73,227,102,105,80,80,103,435,156,109],listB,{wrap:[1,7,8],links:[[9,'查原文 ↗']],numbers:{4:'hh:mm',5:'hh:mm'},tall:22,tab:'#467390'});
fill(blocks,'G',nBlo,i=>'=ROUND((F'+i+'-E'+i+')*1440,0)');
const col=(s,c,n)=>"'"+s.name+"'!$"+c+"$2:$"+c+"$"+n;
for(let [c,term] of [['F','班次'],['G','模板']])fill(calendar,c,nCal,i=>'=COUNTIFS('+col(blocks,'B',nBlo)+',B'+i+','+col(blocks,'C',nBlo)+',"'+term+'")');
fill(calendar,'H',nCal,i=>'=COUNTIF('+col(majors,'B',nMaj)+',B'+i+')');
fill(calendar,'I',nCal,i=>'=COUNTIFS('+col(majors,'B',nMaj)+',B'+i+','+col(majors,'H',nMaj)+',4)');
const dataCodes=unique(detail.map(r=>r.id+'-'+r.subject));
const sourceCode=x=>'S'+String(dataCodes.indexOf(x.id+'-'+x.subject)+1).padStart(2,'0');
const details=detail.map(x=>[sourceCode(x),short(x.id),x.subject,x.course,x.ref,x.section,x.type,x.index,x.total,x.days,clock(x.start),clock(x.end),null,dt(x.first),dt(x.last),x.complete?'齐全':'待核',x.note]);
const nDetail=grid(classes,'SectionMeetings',['来源组','学校','科目','课程号','班号','班别','课型原文','行序','行数','星期代码','上课','下课','单次分钟','开始日期','结束日期','班次时间','时段说明'],
 [83,101,102,136,128,78,205,74,74,105,80,80,100,120,120,104,235],details,{lock:2,numbers:{10:'hh:mm',11:'hh:mm',13:'yyyy-mm-dd',14:'yyyy-mm-dd'},tall:18});
fill(classes,'M',nDetail,i=>'=IF(COUNT(K'+i+':L'+i+')=2,ROUND((L'+i+'-K'+i+')*1440,0),"")');
const basic=['来源组','学校','科目'];
const groups=dataCodes.map(code=>detail.filter(x=>x.id+'-'+x.subject===code));
const rawstats=groups.map(g=>{
 const r=g[0],fixed=g.filter(x=>x.start),m=fixed.map(x=>x.minutes).sort((a,b)=>a-b),h=Math.floor(m.length/2);
 const median=m.length%2?m[h]:(m[h-1]+m[h])/2;
 return [sourceCode(r),short(r.id),r.subject,unique(g.map(x=>x.course)).length,g.filter(x=>x.index===1).length,g.filter(x=>x.index===1&&x.complete).length,null,g.filter(x=>x.index===2).length,g.length,fixed.length,null,median,Math.min(...fixed.map(x=>clock(x.start))),Math.max(...fixed.map(x=>clock(x.end))),r.url];
});
const nSub=grid(subjects,'DisciplineSummary',[...basic,'课程号数','班次数','时间齐全班','待核班','多行班','记录行数','定时行数','无定时行数','中位分钟','最早开始','最晚结束','课表来源'],
 [90,108,105,99,91,119,91,91,102,102,114,103,100,100,117],rawstats,{lock:3,numbers:{12:'hh:mm',13:'hh:mm',11:'0.0'},links:[[14,'原始课表 ↗']],tall:26});
fill(subjects,'G',nSub,i=>'=E'+i+'-F'+i);
fill(subjects,'K',nSub,i=>'=I'+i+'-J'+i);
const distrib=groups.map(g=>{
 const r=g[0],fixed=g.filter(x=>x.start),num=fn=>fixed.filter(fn).length;
 return [sourceCode(r),short(r.id),r.subject,fixed.length,...[50,75,80,110].map(m=>num(x=>x.minutes===m)),num(x=>x.minutes>110),num(x=>x.minutes<110&&![50,75,80].includes(x.minutes)),...Array.from('MTWRFSU').map(d=>num(x=>x.days.includes(d))),null,null,null];
});
const nPat=grid(patterns,'MeetingFrequencies',[...basic,'定时行数','50 分钟','75 分钟','80 分钟','110 分钟','超 110 分','其他短课','周一','周二','周三','周四','周五','周六','周日','每周合计','50 或 75 占比','分组差额'],
 [90,108,105,104,100,100,100,105,103,106,75,75,75,75,75,75,75,110,134,103],distrib,{lock:3,numbers:{18:'0.0%'},tall:26});
fill(patterns,'R',nPat,i=>'=SUM(K'+i+':Q'+i+')');fill(patterns,'S',nPat,i=>'=(E'+i+'+F'+i+')/D'+i);fill(patterns,'T',nPat,i=>'=D'+i+'-SUM(E'+i+':J'+i+')');
patterns.getRange('T2:T'+nPat).conditionalFormats.add('cellIs',{operator:'notEqual',formula:0,format:{fill:'#FDE6DA',font:{bold:true,color:gold}}});
const results=benchmark.map(x=>[short(x.id),x.fields.join(' × '),x.pool.join(' × '),x.cases,x.baseline,null,x.success,null,null,null,null,.95,null]);
const nMod=grid(model,'Compatibility',['学校','每科选一门','候选课程号数','组合总数','首班可排','首班比例','换班可排','换班比例','新增可排','仍有冲突','增加百分点','目标比例','时间门槛'],
 [108,275,175,114,116,108,115,105,111,110,130,110,130],results,{lock:1,tall:27,numbers:{3:'#,##0',4:'#,##0',5:'0.00%',6:'#,##0',7:'0.00%',8:'#,##0',9:'#,##0',10:'0.00',11:'0%'} ,tab:'#1F5964'});
for(const [c,f] of Object.entries({F:'E@/D@',H:'G@/D@',I:'G@-E@',J:'D@-G@',K:'(H@-F@)*100',M:'IF(H@>=L@,"仅时间达标","未达标")'}))fill(model,c,nMod,i=>'='+f.replaceAll('@',String(i)));
model.getRange('M2:M5').conditionalFormats.addCustom('=H2<L2',{fill:'#FDE9D8',font:{color:gold,bold:true}});


const yearRows=[];
for(const field of ['计算机相关','经济学相关','其他专业']){
 const paths=schools.flatMap(s=>s.majors.filter(m=>m.field===field).map(m=>({...m,school:s.cn})));
 const campuses=unique(paths.map(m=>m.school));
 const full=paths.filter(m=>m.years.every(Boolean));
 yearRows.push([field,campuses.length,paths.length,...[0,1,2,3].map(i=>paths.filter(m=>m.years[i]).length),full.length,unique(full.map(x=>x.school)).length,null]);
}
const nYear=grid(yearly,'YearCoverage',['专业方向','覆盖学校','路径数','大一有记录','大二有记录','大三有记录','大四有记录','四年均有记录','四年覆盖学校','年级格覆盖率'],[164,109,104,123,123,123,123,134,139,145],yearRows,{lock:1,numbers:{9:'0.0%'},tall:27,tab:'#467390'});
fill(yearly,'J',nYear,i=>'=SUM(D'+i+':G'+i+')/(4*C'+i+')');
band(yearly,6,'01   如何判断覆盖',10);
[
 '大一至大四分别计有明确资料的专业路径数。“四年覆盖学校”指该校在此方向至少有一条路径四个年级均有信息。',
 '年级格覆盖率 = 四个年级的非空格数 ÷（专业路径数 × 4）。同一校可有多条路径。计数包括建议、申报节点和荣誉路线。',
 '计算机相关指名称中含 Computer Science 的路径，含交叉方向。经济学相关指名称以 Economics 开头的其余路径。其余归入其他专业。',
 '这是本次取样的资料覆盖情况。年级记录多不能用来判断培养难度、选课成功率或实际就读人数。'
].forEach((t,i)=>line(yearly,7+i,t,i===3?gold:dark,23));
band(yearly,12,'02   逐校核对',10);
groupHeader(yearly,13,['学校简称或校名','路径数','大一','大二','大三','大四','四年均有','空白格数','覆盖率','学制']);
const perSchool=schools.map(s=>[s.cn,s.majors.length,...[0,1,2,3].map(i=>s.majors.filter(m=>m.years[i]).length),s.majors.filter(m=>m.years.every(Boolean)).length,null,null,s.system==='semester'?'学期制':'学季类']);
rng(yearly,14,0,41,10).values=perSchool;
let yrzone=rng(yearly,14,0,41,10);
yrzone.format.font=font();yrzone.format.rowHeight=25;yrzone.format.verticalAlignment='center';
rng(yearly,14,0,41,1).format.columnWidthPx=232;
for(let j=15;j<=54;j+=2)rng(yearly,j,0,1,10).format.fill=tint;
yearly.getRange('H14:I54').formulas=schools.map((_,k)=>['=4*B'+(k+14)+'-SUM(C'+(k+14)+':F'+(k+14)+')','=1-H'+(k+14)+'/(4*B'+(k+14)+')']);
fmt(yearly,'I14:I54','0.0%');
yearly.freezePanes.unfreeze();
const groupedLevel=[];
for(const g of groups.slice(0,8)){
 const top=g[0],atCorn=top.id===15;
 for(let i=1;i<=(atCorn?4:3);i++){
  const sample=g.filter(x=>Number(x.course.split(' ')[1][0])===i),times=sample.filter(x=>x.start);
  const sorted=times.map(x=>x.minutes).sort((a,b)=>a-b),mid=Math.floor(sorted.length/2);
  const group=atCorn?['入门','低阶','高阶','高阶进阶'][i-1]:['低阶','低阶','高阶'][i-1];
  groupedLevel.push([sourceCode(top),short(top.id),top.subject,(atCorn?(i===1?1100:i*1000):i*100)+'–'+((i+1)*(atCorn?1000:100)-1),group,
   unique(sample.map(r=>r.course)).length,sample.filter(r=>r.index===1).length,sample.length,times.length,sample.length-times.length,
   sorted.length%2?sorted[mid]:(sorted[mid-1]+sorted[mid])/2,Math.min(...times.map(r=>clock(r.start))),Math.max(...times.map(r=>clock(r.end))),times.filter(r=>r.minutes>90).length]);
 }
}
grid(levels,'NumberBands',[...basic,'课号区间','课程层级','课程号数','班次数','记录行数','定时行数','无定时行数','中位分钟','最早开始','最晚结束','超 90 分钟行'],[85,110,104,128,112,105,98,105,105,122,108,108,108,131],groupedLevel,{lock:3,tall:22,numbers:{10:'0.0',11:'hh:mm',12:'hh:mm'}});

function band(s,i,txt,cols=7){
 const row=rng(s,i,0,1,cols);row.format.fill='#DEEAF1';row.format.rowHeight=22;
 const x=s.getRange('A'+i);x.values=[[txt]];x.format.font=font(11,navy,true);
}
function line(s,i,t,color=muted,height=20){
 let c=s.getRange('A'+i);c.values=[[t]];c.format.font=font(10,color);c.format.rowHeight=height;
}
function groupHeader(s,i,arr){let r=rng(s,i,0,1,arr.length);r.values=[arr];header(r)}
function formulaRow(s,i,j,forms){
 let r=rng(s,i,j,1,forms.length);r.formulas=[forms.map(v=>'='+v)];
 r.format.font=font(11,navy,true);r.format.rowHeight=24;
}
band(model,7,'01   如何解读',10);
[
'此处测试已公布课表的时间兼容性。每一行是一组独立的假设选课需求。不同组合等权，不按学生人数加权。',
'每个学科选一个课程号。只取 8 月 24 日开始、覆盖全学期、所有时段明确且含 LEC 或 Lecture 的班号。该班号下的所有时段须一起满足。',
'默认先取各课程号数值最小的班号，再允许在同一课程号下换班。换班可排包含首班已可排的组合。候选范围不随结果调整。',
'两段在相同日期相交才冲突。结束恰逢开课允许衔接。按常规周比较，不另扣节假日，无通勤缓冲。独立枚举复核每个组合与返回的班号。',
'缺少单独班号的实验、讨论课联选关系时，不推断它们可以选上。未检查容量、先修、专业限制、考试、同课异号和跨楼移动。',
'“仅时间达标”只指本行样本的换班比例。课程号集合、学生需求或可用资源变化后须重新测试。不能把四行合成一项全美可行率。'
].forEach((t,j)=>line(model,8+j,t,j===5?gold:dark,23));
band(model,15,'02   正式验收',10);
[
'建议按学校、学期、专业和年级预先留出独立请求。分母为全部合规且事先锁定的需求单，分子为在时限内通过完整独立校验的需求单。',
'每单须安排全部课程及其必选环节，分别核对资格、人数上限、可用资源、例外日期和移动时间。缺数据、超时、无解、人工删课均不得计为成功。',
'同时报告总体和各组结果、样本量及不确定性。若要声明各校均达到目标，应在各预设组核验门槛，保留独立的外部验证学期。',
'该目标仍待验证。工作簿的四个假设情景不含真实学生选课单。'
].forEach((t,j)=>line(model,16+j,t,j===3?gold:dark,23));
const notes=[
['范围','发布时间','2027 版 U.S. News Best Colleges 于 2026 年 9 月 22 日发布。选取 National Universities 排名前 40 名（含并列），只收本科。', 'https://www.prnewswire.com/news-releases/mit-claims-no-1-spot-in-us-news-2027-best-colleges-rankings-302885278.html'],
['范围','排名复核 1','发布方新闻稿用于确认版本和头部名次。完整榜单采用 Forward Pathway 公开转载。第 34 名并列 8 校，下一档为第 42 名，合计 41 校。','https://www.forwardpathway.us/us-colleges-ranking'],
['范围','排名复核 2','以 PrepsReview 汇编的名次表再次比对学校和名次。两份汇编都是二手来源，可能共享上游出处。并列组内的先后顺序不代表额外名次。','https://www.prepsreview.com/data/us-university-rankings-2027.csv'],
['取数','时间与抽样','2026 年 12 月 19 日整理。经 Exa 检索并按校方资料核对。采用学校所在地本地时间。学期为 2026 秋季，模板和培养方案的版本单独标记。动态网页可能更新。'],
['取数','本科界限','以本科目录、路径、科目号及院系说明选取。仅收本科一侧记录。部分本科课可与另一层级合开，不据此计入另一层级。不同校同样课号无可比性。'],
['逐校对照','学制','按常规本科教学分学期制和学季类。后者含 Caltech 的 First Term。以首末上课日为准，不含迎新和期末考试。特殊院系、短学段及调课见备注。'],
['逐校对照','数据缺口','未单列末次授课日的学校保留空值，不能按考试周倒推。模板时段为零只表示未收录。链接指向原文或校方提供下载的入口。'],
['专业与年级','如何使用','每校至少两条本科专业路径，优先计算机和经济学。按校方示例、院系建议、申请或论文节点摘录，含历史路径。四年均有线索只表示四个年级均有信息。'],
['专业与年级','年级解释','Y1 至 Y4 指建议修读阶段或适用节点。连续 8 学期样表按两学期为一年整理。空白表示未核实到指定年级。课程层级不等于就读年级，示例不得直接写成必修约束。'],
['周课时段','两类证据','班次指 2026 秋季公开课程或院系预告。模板指校方允许的排法示例，有些是历史版本。一班可能多行，同一模板可有多种排法。未用样例条数估计全校开课频率。'],
['周课时段','星期与时长','M、T、W、R、F、S、U 依次为周一至周日。MWF 表示周一、三、五。单次分钟按表列时刻相减。部分学校含换课时间，发生换算的行另有说明。'],
['学科统计','去重','班次明细通过来源组关联学科统计中的原始课表。学校与科目内按课程号计课程，按班号计班次。合开课可能跨号，不能把这些数字当成独立教室或学生人数。'],
['学科统计','时间齐全','一个班号有多行时，所有行均有星期和起止时间才计时间齐全。中位分钟按有固定时间的行计算，最早与最晚为样本边界。未定时的行保留但不参与时长计算。'],
['日常分布','计数单位','同一行的 TR 在时长分布计一条，在周二与周四各计一次。每周合计是各时段典型周次数之和，含短学段，不能解释为同一个日历周的实际课量。'],
['日常分布','分组核对','其他短课为 110 分钟以下且不属于 50、75、80 分钟的行。分组差额为定时行数减去六档频数之和，正常为零。原始统计是数据快照，刷新时需重新提取汇总。'],
['班次明细','S01–S04','康奈尔 FA26 公开课程名册。CS、ECON、MATH、BIOMG 取 1100–4999 课程号。1000 段非学位课程、5000 及以上不计。无周课时刻者仍保留。','https://courses.cornell.edu/general-information/course-numbering/'],
['班次明细','S05–S08','UIUC 课程表 XML。CS、ECON、MATH、MCB 取 100–399 课程号且 statusCode 和 sectionStatusCode 均为 A。排除 400 级本科研究生混合层及更高等级。','https://catalog.illinois.edu/general-information/'],
...plus.map((x,i)=>['班次明细','S'+(i?'10':'09'),x.scope,x.url]),
['班次明细','比较限制','生命科学的 BIOMG 和 MCB 属于不同科目。纽约大学与维克森林大学样本只涵盖各自一个系，未逐班提供学期起止日期。四校样本不可外推至 41 校或全美。'],
['按课号分层','层级与年级','只列有官方分层依据的两个校区。按课程号首位分组，再按校方定义标示课程难度层级。数值分布不反映学生就读年级。编号规则与上方 S01–S08 一致。'],
['组合检验','校验范围','只读取康奈尔和 UIUC 时间明确的全学期讲课班号。另附匿名时段数据、筛选脚本和逐组合结果，能独立复算。完整学期末日分别取 12 月 7 日、12 月 9 日。'],
['系统设计','录入规则','先明确学校、学期、学段起止日期和调课例外，再按课号与班号连接讲课及必选小班。即使只调整一门课，也要检查所有联选时段。容量与资格需另有可信数据。']
].map(a=>[a[0],a[1],a[2],a[3]??null]);
grid(methods,'StudyNotes',['位置','核查项目','统计定义与使用限制','参考链接'],[142,159,710,130],notes,{wrap:[1,2],links:[[3,'核查原文 ↗']],tall:30,tab:'#728398'});
init(main,[215,132,143,132,141,142,155],28,navy);
title(main,2,'美国大学本科排课调查    /    2026 年秋季');
main.getRange('A2:G2').format.borders={bottom:{style:'thin',color:'#406A87'}};
line(main,3,'U.S. News 2027 National Universities    ·    名次 ≤ 40，含并列    ·    2026 年 12 月 19 日整理');
groupHeader(main,5,['调查范围','学校数','学期制','学季类','有班次时段','有模板示例','首末日齐全']);
main.getRange('A6').values=[['本科常规教学']];formulaRow(main,6,1,['COUNT('+col(calendar,'A',nCal)+')',...['学期制','学季类'].map(t=>'COUNTIF('+col(calendar,'C',nCal)+',"'+t+'")'),...['F','G'].map(c=>'COUNTIF('+col(calendar,c,nCal)+',">0")'),'COUNT('+col(calendar,'E',nCal)+')']);
groupHeader(main,8,['培养资料','路径数','大一有线索','大二有线索','大三有线索','大四有线索','四年均有线索']);
main.getRange('A9').values=[['专业路径或修读节点']];formulaRow(main,9,1,['COUNT('+col(majors,'A',nMaj)+')',...['D','E','F','G'].map(c=>'COUNTA('+col(majors,c,nMaj)+')'),'COUNTIF('+col(majors,'H',nMaj)+',4)']);
line(main,10,'优先对照计算机与经济学。「分年统计」包括课程、申报和毕业节点，部分采用历史样表。空白表示没有核实到明确安排。');
groupHeader(main,12,['逐班抽样','课程号数','班次数','时间齐全班','排课记录行','定时行数','50 或 75 分占比']);
main.getRange('A13').values=[['4 校 · 10 个校系样本']];formulaRow(main,13,1,[...['D','E','F','I','J'].map(c=>'SUM('+col(subjects,c,nSub)+')'),'(SUM('+col(patterns,'E',nPat)+')+SUM('+col(patterns,'F',nPat)+'))/F13']);
fmt(main,'B13:F13','#,##0');fmt(main,'G13','0.00%');
line(main,14,'逐班样本为康奈尔、UIUC、纽约大学和维克森林大学。每条时段计一次，排除无固定时间的行。各校抽样量不同。');
groupHeader(main,16,['时间兼容性压力测试','需求门数','组合总数','首班比例','换班比例','仍有冲突','时间门槛']);
benchmark.forEach((x,i)=>{
 const j=17+i;main.getRange('A'+j+':B'+j).values=[[short(x.id),x.fields.length]];
 formulaRow(main,j,2,['D','F','H','J','M'].map(c=>"'组合检验'!"+c+(2+i)));
 if(i%2===1)main.getRange('A'+j+':G'+j).format.fill=tint;
});
fmt(main,'D17:E20','0.00%');fmt(main,'C17:C20','#,##0');fmt(main,'F17:F20','#,##0');
line(main,21,'仅检验已公布时段。每科抽一门组成所有可能的需求，允许在同一课程号下换班。未检验选课资格、学位进度与余位。',dark);
line(main,22,'四种情景中仅一种的时间兼容率达到 95%。目前没有证据支持对真实学生或其他学校作出 95% 的保证。',gold,24);
band(main,24,'阅读顺序');
line(main,25,'01    在「逐校对照」筛选学校，再按校名查看「专业与年级」及「周课时段」。蓝色链接可打开原始资料。');
line(main,26,'02    在「学科统计」选定来源组，用相同编号核对「日常分布」和「班次明细」。星期代码 R 代表周四。');
line(main,27,'03    「组合检验」列出换班收益和验收口径。「方法与口径」解释排名来源、版本、空缺和课程号范围。');

for(const [s,address] of [[main,'G17:G20'],[model,'M2:M5'],[classes,'P2:P1484'],[classes,'J2:J1484'],[blocks,'D2:D188'],[blocks,'C2:C188'],[calendar,'C2:C42'],[calendar,'A2:A42'],[majors,'A2:A'+nMaj],[blocks,'A2:A188'],[majors,'H2:H'+nMaj],[calendar,'I2:I42'],[yearly,'J14:J54']])s.getRange(address).format.horizontalAlignment='center';
fmt(classes,'E2:F1484','@');fmt(blocks,'G2:G188','0" 分"');
main.getRange('G17:G20').conditionalFormats.addCustom('=E17<0.95',{fill:'#FFEDDE',font:{color:gold}});
wb.recalculate();
console.log('Summary',JSON.stringify([6,9,13,17,20].map(i=>main.getRange('A'+i+':G'+i).values[0])));
console.log((await wb.inspect({kind:'table',maxChars:450,tableMaxRows:2,tableMaxCols:3})).ndjson);
console.log((await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#N/A|#NAME\\?|#NUM!|#NULL!',options:{useRegex:true,maxResults:5},maxChars:280})).ndjson);
const previews=['A1:G27','A1:L7','A1:I5','A1:J19','A1:J8','A1:O11','A1:T11','A1:N9','A1:Q8','A1:M19','A1:D9'];
for(let [i,sheetName] of tabs.entries()){
 const preview=await wb.render({sheetName,range:previews[i],scale:i===0?1:0.8,format:'png'});
 await fs.writeFile('tab'+i+'.png',new Uint8Array(await preview.arrayBuffer()));
}
await fs.writeFile('specs.json',JSON.stringify(specs));
const f=await SpreadsheetFile.exportXlsx(wb);await f.save('report.xlsx');
