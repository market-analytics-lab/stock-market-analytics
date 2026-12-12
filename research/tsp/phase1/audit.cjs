"use strict";
// Offline diagnostics against a trusted checkout. No regeneration or market calls.
// Run from the project root. Only dated repository code is loaded.
const fs = require("node:fs"), vm = require("node:vm"), crypto = require("node:crypto");
const ctx = vm.createContext({window:{},document:{getElementById:()=>null}});
const w=ctx.window;
function load(name) {
  const file="spx-"+name+".js", src=fs.readFileSync(file);
  console.log(file,crypto.createHash("sha256").update(src).digest("hex"));
  vm.runInContext(src.toString(),ctx,{filename:file,timeout:120000});
}
for (const name of ["long-ohlc","ohlc-data","history-data","vix-data","breadth-data",
  "turning-points","candle-report","candle-advanced-data","pattern-engine","pattern-context","timing-indicators"]) load(name);
const {SPX_HISTORY:h,SPX_OHLC:o,SPX_LONG_OHLC:l,SPX_TURNING:t,SPX_VIX:v,
  SPX_BREADTH:b,SPX_CANDLE_REPORT:c,SPX_ADVANCED_CANDLES:a,SPX_TIMING_MATH:tm}=w;
for (const [name,rows] of Object.entries({long:l.daily,recent:o.daily,monthly:h.monthly,
  vix:v.monthly,breadth:b.daily})) {
  console.log(name,rows.length,rows[0][0],rows.at(-1)[0],"non-increasing dates",
    rows.filter(([d],i)=>i&&d<=rows[i-1][0]).length);
}
const index=new Map(l.daily.map(r=>[r[0],r]));
console.log("recent mismatches",o.daily.filter(r=>JSON.stringify(index.get(r[0]))!==JSON.stringify(r)).length);
console.log("OHLC violations", l.daily.filter(([,op,hi,lo,cl])=>
  ![op,hi,lo,cl].every(x=>Number.isFinite(x)&&x>0)||hi<Math.max(op,cl)||lo>Math.min(op,cl)).length);
const flat=l.daily.filter(r=>r[2]-r[3]<=.011);
console.log("near-flat",flat.length,"since 1962",flat.filter(r=>r[0]>="1962").length);
console.log("open equals preceding close by decade");
for(let d=1960;d<=2020;d+=10) {
  const rows=l.daily.filter(r=>+r[0].slice(0,4)>=Math.max(1962,d)&&+r[0].slice(0,4)<d+10);
  console.log(d,rows.filter((r,i)=>i&&r[1]===rows[i-1][4]).length,rows.length-1);
}
console.log("labels",t.points.length,t.counts,t.latest,"breadth universe",b.nConstituents);
console.log("candidates",c.candidatesGenerated,a.featureCount,a.combinationCount,a.samples);
for(const id of Object.keys(a.studies)){
  const first=c.analysis[id].leaders[0], next=a.studies[id].leaders[0];
  console.log(id,first.id,first.train,first.test,next.id,next.holdout);
}
const prices=l.daily.map(([time,,,,close])=>({time,close}));
for(const fn of [tm.fabian,tm.coppock]){
  const res=fn(prices,tm.defaults);
  console.log(fn.name,res.events.length,tm.matchToTurns(res.events,t.points,prices.map(x=>x.time),15));
}
function stats(){
  const m=w.SPX_PATTERN_ENGINE;
  console.log("model",m.testTo,m.trainingLastMatured,m.latestDate,m.latestForecast);
  for(const e of m.evaluations)console.log(e.code,e.tested,e.events,e.topHits,e.topCount,e.brierSkill);
  const x=w.SPX_MARKET_CONTEXT.vix;
  console.log("VIX eligible",x.eligibleMonths,x.conditional.find(g=>g.code==="JL").groups);
}
stats();
w.SPX_HISTORY={...h,monthly:h.monthly.filter(r=>r[0]<=h.lastCompleteMonth),latestMonthPartial:false};
load("pattern-engine");load("pattern-context");stats();
// Independently reconstruct the fixed earlier-era summary by changing only
// the evaluation origin and ending the inputs after the last label matures.
load("era-report");
const engine=fs.readFileSync("spx-pattern-engine.js","utf8");
if(engine.split('"1990-01-01"').length!==2)throw Error("unexpected evaluation origin");
w.SPX_HISTORY={...h,monthly:h.monthly.filter(r=>r[0]<="1991-03-01"),
  lastCompleteMonth:"1991-03-01",latestMonthPartial:false};
vm.runInContext(engine.replace('"1990-01-01"','"1930-01-01"'),ctx,{timeout:120000});
const early=w.SPX_PATTERN_ENGINE;
console.log("reconstructed era",early.testFrom,early.testTo);
for(const x of early.evaluations) {
  const y=w.SPX_EARLIER_ERA.ev.find(row=>row.code===x.code);
  console.log(x.code,x.tested,x.events,x.topHits,x.brierSkill,"matches",
    ["tested","events","topHits","topCount","topRate","topLift","brierSkill"].every(k=>Math.abs(x[k]-y[k])<1e-10));
}
