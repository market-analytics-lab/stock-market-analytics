"use strict";
/* Verify true weekly Fabian SMA and monthly Coppock formula on dated bars.
 * No future month/week OHLC can leak onto earlier indicator dates.
 */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const vm=require("node:vm");

const ctx=vm.createContext({
  window:{},
  document:{getElementById:()=>null},
  console,Date,Number,Math,Array,Map,Set
});
const script=fs.readFileSync("spx-timing-indicators.js","utf8");
assert.doesNotThrow(()=>new Function(script));
vm.runInContext(script,ctx,{filename:"spx-timing-indicators.js",timeout:15000});
const t=ctx.window.SPX_TIMING_MATH;
assert(t);
assert.equal(t.defaults.fabianWeeks,39);
assert.equal(t.defaults.coppockLong,14);
assert.equal(t.defaults.coppockShort,11);
assert.equal(t.defaults.coppockWma,10);
const options=t.sanitize({
  fabianWeeks:1000,fabianBuffer:-1,fabianConfirm:20,
  coppockLong:-8,coppockShort:999,coppockWma:2,coppockThreshold:25,
  coppockMode:"unsupported",compareDays:-1
});
assert.equal(options.fabianWeeks,104);
assert.equal(options.fabianBuffer,0);
assert.equal(options.fabianConfirm,5);
assert.equal(options.coppockLong,2);
assert.equal(options.coppockShort,60);
assert.equal(options.coppockThreshold,0);
assert.equal(options.coppockMode,"trough");
assert.equal(options.compareDays,0);
// Four completed Friday weekly closes with a known 2-week SMA.
const fridays=[
  ["2024-01-05",100],["2024-01-12",110],
  ["2024-01-19",120],["2024-01-26",90]
].map(([time,close])=>({time,close}));
let f=t.fabian(fridays,{fabianWeeks:2,fabianBuffer:0,fabianConfirm:1});
assert.equal(f.completeWeeks,4);
assert.equal(f.table[0].ma,105);
assert.equal(f.table[1].ma,115);
assert.equal(f.table[2].ma,105);
assert.equal(f.events.some(e=>e.date==="2024-01-12"),false,
  "First observed SMA is a baseline, not an up-cross signal");
assert.equal(f.events.at(-1).date,"2024-01-26");
assert.equal(f.events.at(-1).direction,"down");
const delayed=t.fabian(fridays,{fabianWeeks:2,fabianConfirm:2});
assert(delayed.events.length<=f.events.length);
assert(t.fabian(fridays,{fabianWeeks:3}).table.length<f.table.length);
// Adding a midweek future close MUST NOT update the current still-unfinished week.
const extended=[...fridays,{time:"2024-01-29",close:500}];
const noPartial=t.fabian(extended,{fabianWeeks:2});
assert.equal(noPartial.completeWeeks,4);
assert.equal(noPartial.lastCompletedWeek,"2024-01-26");
assert.deepEqual(JSON.parse(JSON.stringify(noPartial.events)),
  JSON.parse(JSON.stringify(f.events)));
const regularMonth=[
  ["2020-01-31",100],["2020-02-28",110],
  ["2020-03-31",120],["2020-04-30",132],
  ["2020-05-29",145.2],["2020-06-30",145.2],
  ["2020-07-31",110],["2020-08-31",120]
].map(([time,close])=>({time,close}));
const c=t.coppock(regularMonth,{coppockShort:1,coppockLong:2,coppockWma:2});
assert(c.table.length>=3);
function expected(i,rows){
  const rate=j=>100*(rows[j].close/rows[j-1].close-1)+
     100*(rows[j].close/rows[j-2].close-1);
  return (rate(i-1)+2*rate(i))/3;
}
assert(Math.abs(c.table[0].value-expected(3,regularMonth))<1e-10);
assert.equal(c.table[0].date,"2020-04-30");
assert(!c.plot.find(x=>x.time==="2020-03-31").value,
  "Earlier March data must not receive an April WMA value");
const shorter=t.coppock(regularMonth,{coppockShort:1,coppockLong:2,coppockWma:3});
assert(shorter.table.length<c.table.length);
const noLeak=[...regularMonth,{time:"2020-09-01",close:999}];
assert.equal(t.coppock(noLeak,{coppockShort:1,coppockLong:2,coppockWma:2}).lastCompletedMonth,
  "2020-08-31");
// Historic 1957+ archive must give enough real daily observations for both.
const historyScript=fs.readFileSync("spx-long-ohlc.js","utf8");
vm.runInContext(historyScript,ctx,{filename:"spx-long-ohlc.js",timeout:30000});
const rows=ctx.window.SPX_LONG_OHLC.daily.map(([time,open,high,low,close])=>
  ({time,open,high,low,close}));
const F=t.fabian(rows,t.defaults),C=t.coppock(rows,t.defaults);
assert(F.completeWeeks>3000);
assert(C.completedMonths>500);
assert(F.line.length>10000);
assert(C.plot.length===rows.length,"Daily Coppock axis must align 1:1 with SPX candles");
assert(F.events.length>0&&C.events.length>0);
const fastF=t.fabian(rows,{fabianWeeks:13,fabianBuffer:.5,fabianConfirm:2});
assert(fastF.table.length>F.table.length);
const fastC=t.coppock(rows,{coppockLong:8,coppockShort:5,coppockWma:4});
assert(fastC.table.length>C.table.length);
const labelsScope=vm.createContext({window:{}});
vm.runInContext(fs.readFileSync("spx-turning-points.js","utf8"),labelsScope);
const labels=labelsScope.window.SPX_TURNING.points;
const match=t.matchToTurns(F.events,labels,rows.map(r=>r.time),20);
assert.equal(match.highs,88);
assert.equal(match.lows,87);
assert(match.matchedHighs<=match.highs&&match.matchedLows<=match.lows);
const html=fs.readFileSync("index.html","utf8");
for(const id of [
 "timing-fabian-weeks","timing-fabian-buffer","timing-fabian-confirm",
 "timing-fabian-visible","timing-fabian-signals","timing-coppock-long",
 "timing-coppock-short","timing-coppock-wma","timing-coppock-threshold",
 "timing-coppock-mode","timing-coppock-visible","timing-coppock-signals",
 "timing-compare-days","timing-apply","timing-reset","timing-coppock-plot"
])assert(html.includes('id="'+id+'"'),"Missing editable indicator control "+id);
assert(html.indexOf("spx-candle-explorer.js")<html.indexOf("spx-timing-indicators.js"));
assert(fs.readFileSync("spx-candle-explorer.js","utf8").includes("window.SPX_SECONDARY_CHART="));

// Render the controls in a minimal DOM/chart harness and verify interactive
// changes affect overlays and are persisted without modifying price candles.
const elements=new Map();
function make(id,{type="number",tagName="INPUT",value="",checked=false}={}){
  const e={id,type,tagName,value,checked,events:{},style:{},
    clientWidth:1000,clientHeight:190,
    addEventListener(k,fn){this.events[k]=fn;}};
  elements.set(id,e);return e;
}
make("candle-explorer");make("timing-coppock-plot");
make("timing-fabian-status");make("timing-coppock-status");make("timing-reset",{type:"button",tagName:"BUTTON"});make("timing-apply",{type:"button",tagName:"BUTTON"});
const pairs={
  "timing-fabian-weeks":"39","timing-fabian-buffer":"0",
  "timing-fabian-confirm":"1","timing-coppock-long":"14",
  "timing-coppock-short":"11","timing-coppock-wma":"10",
  "timing-coppock-threshold":"0","timing-compare-days":"15"
};
for(const [id,value] of Object.entries(pairs))make(id,{value});
for(const id of ["timing-fabian-visible","timing-fabian-signals",
 "timing-coppock-visible","timing-coppock-signals"])
  make(id,{type:"checkbox",checked:true});
make("timing-coppock-mode",{type:"select-one",tagName:"SELECT",value:"trough"});
const chartCalls=[];
function fakeChart(){
  const scale={
    applyOptions(){},setVisibleLogicalRange(range){this.range=range;},
    getVisibleLogicalRange(){return{from:20,to:200}},
    subscribeVisibleLogicalRangeChange(cb){this.synced=cb;}
  };
  return {
    series:[],timeScale(){return scale;},
    addSeries(){
      const series={data:[],markers:[],setData(v){this.data=v;},
        createPriceLine(){}};
      this.series.push(series);return series;
    },
    resize(){},applyOptions(){}
  };
}
const fakePriceChart=fakeChart();
const host={full:rows,chart:fakePriceChart,surface:{clientWidth:1000}};
let oscChart;
const L={
  LineSeries:{},
  createSeriesMarkers(series){return{setMarkers(markers){series.markers=markers;}}},
  createChart(){oscChart=fakeChart();return oscChart;}
};
const saves={};
const ui=vm.createContext({
  window:{SPX_SECONDARY_CHART:host,LightweightCharts:L,SPX_TURNING:labelsScope.window.SPX_TURNING},
  document:{getElementById(id){return elements.get(id)||null;}},
  localStorage:{getItem(key){return saves[key]||null},
    setItem(key,val){saves[key]=val;}},
  console,Date,Number,Math,Array,Map,Set
});
vm.runInContext(script,ui,{timeout:45000});
assert.equal(fakePriceChart.series.length,1);
assert.equal(oscChart.series.length,1);
assert.equal(fakePriceChart.series[0].data.length>10000,true);
assert.equal(oscChart.series[0].data.length,rows.length);
assert(ui.window.SPX_TIMING_LAST);
const original=ui.window.SPX_TIMING_LAST;
const attr=elements.get("timing-fabian-weeks");
attr.value="13";attr.events.change();
assert.equal(ui.window.SPX_TIMING_LAST.settings.fabianWeeks,13);
assert(ui.window.SPX_TIMING_LAST.fabian.table.length>original.fabian.table.length);
const wma=elements.get("timing-coppock-wma");
wma.value="4";wma.events.change();
assert.equal(ui.window.SPX_TIMING_LAST.settings.coppockWma,4);
assert(ui.window.SPX_TIMING_LAST.coppock.table.length>original.coppock.table.length);
elements.get("timing-fabian-visible").checked=false;
elements.get("timing-fabian-visible").events.change();
assert.equal(fakePriceChart.series[0].data.length,0);
assert.equal(ui.window.SPX_TIMING_LAST.settings.fabianVisible,false);
assert(saves["spx-timing-attrs-v1"].includes('"fabianVisible":false'));
elements.get("timing-reset").events.click();
assert.equal(ui.window.SPX_TIMING_LAST.settings.fabianWeeks,39);
assert.equal(ui.window.SPX_TIMING_LAST.settings.coppockWma,10);
assert.equal(fakePriceChart.series[0].data.length>10000,true);
assert.equal(elements.get("timing-coppock-wma").value,"10");
assert.equal(elements.get("timing-fabian-visible").checked,true);

console.log("Fabian / Coppock timing tests passed:",F.completeWeeks,
  "weekly closes,",C.completedMonths,"completed monthly closes,",
  F.events.length,"Fabian signals,",C.events.length,"Coppock events");
