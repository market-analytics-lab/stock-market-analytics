"use strict";
/*
 * Adjustable Fabian 39-week timing and Coppock monthly oscillator for the
 * second SPX chart. Weekly/monthly observations are built from genuine daily
 * SPX close records. NO month-level ROC data is fabricated from daily windows.
 * Does not use tomorrow's candle in a signal available today.
 */
(() => {
  const monthOf=d=>d.slice(0,7);
  function mondayOf(date) {
    const day=new Date(date+"T00:00:00Z");
    day.setUTCDate(day.getUTCDate()-((day.getUTCDay()+6)%7));
    return day.toISOString().slice(0,10);
  }
  const clamp=(x,lo,hi,otherwise)=>{
    const v=Number(x);return Number.isFinite(v)?Math.min(hi,Math.max(lo,v)):otherwise;
  };
  const defaults=Object.freeze({
    fabianWeeks:39,fabianBuffer:0,fabianConfirm:1,
    fabianVisible:true,fabianSignals:true,
    coppockLong:14,coppockShort:11,coppockWma:10,coppockThreshold:0,
    coppockMode:"trough",coppockVisible:true,coppockSignals:true,
    compareDays:15
  });
  function sanitize(raw={}) {
    return {
      fabianWeeks:Math.round(clamp(raw.fabianWeeks,2,104,39)),
      fabianBuffer:clamp(raw.fabianBuffer,0,10,0),
      fabianConfirm:Math.round(clamp(raw.fabianConfirm,1,5,1)),
      fabianVisible:raw.fabianVisible!==false,
      fabianSignals:raw.fabianSignals!==false,
      coppockLong:Math.round(clamp(raw.coppockLong,2,60,14)),
      coppockShort:Math.round(clamp(raw.coppockShort,1,60,11)),
      coppockWma:Math.round(clamp(raw.coppockWma,2,48,10)),
      coppockThreshold:clamp(raw.coppockThreshold,-30,0,0),
      coppockMode:["trough","zero","both"].includes(raw.coppockMode)?raw.coppockMode:"trough",
      coppockVisible:raw.coppockVisible!==false,
      coppockSignals:raw.coppockSignals!==false,
      compareDays:Math.round(clamp(raw.compareDays,0,60,15))
    };
  }
  function completedGroups(rows,key,acceptLastFriday=false){
    const groups=[];
    for(const bar of rows) {
      const id=key(bar.time);
      const last=groups.at(-1);
      if(last&&last.group===id){
        last.date=bar.time;last.close=bar.close;last.iEnd=groups.length-1;
      }else {
        groups.push({group:id,date:bar.time,close:bar.close});
      }
    }
    if(groups.length){
      const last=groups.at(-1);
      const day=new Date(last.date+"T12:00:00Z");
      if(acceptLastFriday) {
        if(day.getUTCDay()!==5)groups.pop();
      }else{
        // The final month closes on the final calendar weekday even if
        // the following month's data has not arrived yet. Holiday-shortened
        // weeks without a verified last session are handled conservatively.
        const lastBusiness=new Date(Date.UTC(day.getUTCFullYear(),
          day.getUTCMonth()+1,0,12));
        while(lastBusiness.getUTCDay()===0||lastBusiness.getUTCDay()===6)
          lastBusiness.setUTCDate(lastBusiness.getUTCDate()-1);
        if(last.date<lastBusiness.toISOString().slice(0,10))groups.pop();
      }
    }
    return groups;
  }
  function fabian(rows,options) {
    const o=sanitize(options);
    const weeks=completedGroups(rows,mondayOf,true);
    const line=[],events=[],table=[];
    let rolling=0,wi=-1,prevTrend="neutral",upCount=0,downCount=0,prevValue=null;
    const w=o.fabianWeeks;
    const values=new Array(weeks.length).fill(null);
    for(let i=0;i<weeks.length;i++){
      rolling+=weeks[i].close;
      if(i>=w)rolling-=weeks[i-w].close;
      if(i<w-1)continue;
      values[i]=rolling/w;
      const margin=o.fabianBuffer/100,close=weeks[i].close,ma=values[i];
      const above=close>ma*(1+margin),below=close<ma*(1-margin);
      // The first available 39-week average establishes a baseline.
      // Do not count this as a crossover when no earlier SMA existed.
      if(i===w-1){
        prevTrend=above?"up":below?"down":"neutral";
        upCount=above?1:0;downCount=below?1:0;
        prevValue=ma;
        table.push({date:weeks[i].date,close,ma,above,below});
        continue;
      }
      upCount=above?upCount+1:0;
      downCount=below?downCount+1:0;
      let direction=null;
      if(upCount>=o.fabianConfirm&&prevTrend!=="up"){direction="up";prevTrend="up";}
      if(downCount>=o.fabianConfirm&&prevTrend!=="down"){direction="down";prevTrend="down";}
      if(direction)events.push({date:weeks[i].date,direction,value:close,ma,category:"Fabian"});
      prevValue=ma;
      table.push({date:weeks[i].date,close,ma,above,below});
    }
    let current=null;
    for(const bar of rows) {
      // A weekly close is known on its last completed trading session, not
      // at the start of that week (which would introduce a lookahead).
      while(wi+1<weeks.length && weeks[wi+1].date<=bar.time){
        wi++; if(values[wi]!==null)current=values[wi];
      }
      if(current!==null)line.push({time:bar.time,value:current});
    }
    return {line,events,table,completeWeeks:weeks.length,lastMA:prevValue,
      lastCompletedWeek:weeks.at(-1)?.date||null,settings:o};
  }
  function coppock(rows,options){
    const o=sanitize(options);
    const months=completedGroups(rows,monthOf,false);
    const long=o.coppockLong,short=o.coppockShort,n=o.coppockWma;
    const raw=new Array(months.length).fill(null);
    const computed=new Array(months.length).fill(null);
    const sumWeights=n*(n+1)/2;
    const events=[];
    for(let i=Math.max(long,short);i<months.length;i++){
      raw[i]=100*(months[i].close/months[i-long].close-1)+
             100*(months[i].close/months[i-short].close-1);
      if(i<Math.max(long,short)+n-1)continue;
      let sum=0;
      for(let k=0;k<n;k++)sum+=(k+1)*raw[i-n+1+k];
      computed[i]=sum/sumWeights;
      if(i<2||computed[i-1]===null||computed[i-2]===null)continue;
      const current=computed[i],before=computed[i-1],older=computed[i-2];
      const troughUp=before<o.coppockThreshold&&before<=older&&current>before;
      const peakDown=before>-o.coppockThreshold&&before>=older&&current<before;
      const zeroUp=before<=0&&current>0;
      const zeroDown=before>=0&&current<0;
      const shouldUp=o.coppockMode==="trough"?troughUp:o.coppockMode==="zero"?zeroUp:troughUp||zeroUp;
      const shouldDown=o.coppockMode==="trough"?peakDown:o.coppockMode==="zero"?zeroDown:peakDown||zeroDown;
      if(shouldUp)events.push({date:months[i].date,direction:"up",value:current,category:"Coppock"});
      if(shouldDown)events.push({date:months[i].date,direction:"down",value:current,category:"Coppock"});
    }
    const plot=[],table=[];
    for(let i=0;i<months.length;i++) if(computed[i]!==null)
      table.push({date:months[i].date,value:computed[i]});
    let mi=-1,current=null;
    for(const b of rows){
      // Only carry a completed month's value forward. Never use the
      // final close of a month on days EARLIER than that month-end.
      while(mi+1<months.length && months[mi+1].date<=b.time){
        mi++;if(computed[mi]!==null)current=computed[mi];
      }
      plot.push(current===null?{time:b.time}:{time:b.time,value:current});
    }
    return {plot,events,table,completedMonths:months.length,
      lastValue:table.at(-1)?.value??null,lastCompletedMonth:months.at(-1)?.date||null,
      settings:o};
  }
  function matchToTurns(events,labels,allDates,days){
    const index=new Map(allDates.map((d,i)=>[d,i]));
    const highs=["dH","JH","RH"],lows=["dL","JL","RL"];
    const out={highs:0,lows:0,matchedHighs:0,matchedLows:0};
    for(const label of labels){
      const isHigh=highs.includes(label.code),isLow=lows.includes(label.code);
      if(!isHigh&&!isLow)continue;
      out[isHigh?"highs":"lows"]++;
      const ix=index.get(label.date);
      if(ix===undefined)continue;
      if(events.some(e=>e.direction===(isHigh?"down":"up")&&index.has(e.date)&&
        Math.abs(index.get(e.date)-ix)<=days))
        out[isHigh?"matchedHighs":"matchedLows"]++;
    }
    return out;
  }
  window.SPX_TIMING_MATH={defaults,sanitize,fabian,coppock,matchToTurns,completedGroups};
  const root=document.getElementById("candle-explorer");
  const host=window.SPX_SECONDARY_CHART;
  const lib=window.LightweightCharts;
  if(!root||!host||!lib)return;
  const get=id=>document.getElementById(id);
  const all=host.full,fullDates=all.map(b=>b.time);
  let settings=defaults;
  try {settings=sanitize({...defaults,...JSON.parse(localStorage.getItem("spx-timing-attrs-v1")||"{}")});}
  catch(_) {settings=sanitize(defaults);}
  const ids={
    fabianWeeks:"timing-fabian-weeks",fabianBuffer:"timing-fabian-buffer",
    fabianConfirm:"timing-fabian-confirm",fabianVisible:"timing-fabian-visible",
    fabianSignals:"timing-fabian-signals",coppockLong:"timing-coppock-long",
    coppockShort:"timing-coppock-short",coppockWma:"timing-coppock-wma",
    coppockThreshold:"timing-coppock-threshold",coppockMode:"timing-coppock-mode",
    coppockVisible:"timing-coppock-visible",coppockSignals:"timing-coppock-signals",
    compareDays:"timing-compare-days"
  };
  const line=host.chart.addSeries(lib.LineSeries,{
    color:"#ffd05c",lineWidth:2,lastValueVisible:true,
    priceLineVisible:false,title:"Fabian weekly SMA",crosshairMarkerVisible:true
  });
  const fabianMarkers=typeof lib.createSeriesMarkers==="function"
    ?lib.createSeriesMarkers(line,[]):null;
  const oscRoot=get("timing-coppock-plot");
  const oscillator=lib.createChart(oscRoot,{
    width:oscRoot.clientWidth||host.surface.clientWidth,
    height:oscRoot.clientHeight||200,
    layout:{background:{type:"solid",color:"#101a2a"},textColor:"#9aabc4",
      attributionLogo:true},
    grid:{vertLines:{color:"#223149"},horzLines:{color:"#223149"}},
    timeScale:{borderColor:"#304058",timeVisible:false},
    rightPriceScale:{borderColor:"#304058",scaleMargins:{top:.14,bottom:.15}},
    handleScroll:{mouseWheel:true,pressedMouseMove:true,horzTouchDrag:true},
    handleScale:{mouseWheel:true,pinch:true}
  });
  const curve=oscillator.addSeries(lib.LineSeries,{
    color:"#bba5ff",lineWidth:2,lastValueVisible:true,
    priceLineVisible:false,title:"Coppock (monthly)"
  });
  if(typeof curve.createPriceLine==="function")curve.createPriceLine({
    price:0,color:"#7b849b",lineWidth:1,lineStyle:2,axisLabelVisible:true,title:"Zero"
  });
  const coppockMarkers=typeof lib.createSeriesMarkers==="function"
    ?lib.createSeriesMarkers(curve,[]):null;
  // At least one datapoint on EVERY daily trading date is necessary for
  // matching logical bar indices when the two independently drawn charts sync.
  let controllingRange=false;
  const mainTime=host.chart.timeScale(),oscTime=oscillator.timeScale();
  function synchronize(source,dest){
    if(typeof source.subscribeVisibleLogicalRangeChange!=="function")return;
    source.subscribeVisibleLogicalRangeChange(range=>{
      if(controllingRange||!range)return;
      controllingRange=true;
      try{dest.setVisibleLogicalRange(range);}
      finally{controllingRange=false;}
    });
  }
  synchronize(mainTime,oscTime);
  synchronize(oscTime,mainTime);
  function align(){
    try{
      const r=mainTime.getVisibleLogicalRange?.();
      if(r)oscTime.setVisibleLogicalRange(r);
    }catch(_){}
  }
  function putInputs(){
    for(const [key,id] of Object.entries(ids)){
      const el=get(id);if(!el)continue;
      if(el.type==="checkbox")el.checked=!!settings[key];
      else el.value=String(settings[key]);
    }
  }
  function change(ev){
    const raw={...settings};
    for(const [key,id] of Object.entries(ids)){
      const el=get(id);if(!el)continue;
      raw[key]=el.type==="checkbox"?!!el.checked:
        el.tagName==="SELECT"?el.value:Number(el.value);
    }
    settings=sanitize(raw);
    putInputs();
    try{localStorage.setItem("spx-timing-attrs-v1",JSON.stringify(settings));}catch(_){}
    paint();
  }
  const marks=(events,prefix,up,down)=>events.map(e=>({
    time:e.date,position:e.direction==="up"?"belowBar":"aboveBar",
    shape:e.direction==="up"?"arrowUp":"arrowDown",
    color:e.direction==="up"?up:down,
    text:prefix+(e.direction==="up"?"↑":"↓"),size:1
  })).sort((a,b)=>a.time.localeCompare(b.time));
  function paint(){
    const F=fabian(all,settings),C=coppock(all,settings);
    line.setData(settings.fabianVisible?F.line:[]);
    if(fabianMarkers)fabianMarkers.setMarkers(
      settings.fabianVisible&&settings.fabianSignals?
      marks(F.events,"F","#f1cd48","#ff945d"):[]
    );
    // Keep the complete date axis when hidden: whitespace preserves chart
    // alignment and avoids shifting all other chart markers.
    curve.setData(settings.coppockVisible?C.plot:all.map(b=>({time:b.time})));
    if(coppockMarkers)coppockMarkers.setMarkers(settings.coppockVisible&&settings.coppockSignals?
      marks(C.events,"C","#7ee0b1","#d4a0fc"):[]
    );
    const panel=get("timing-coppock-panel");
    if(panel)panel.style.display=settings.coppockVisible?"":"none";
    if(settings.coppockVisible)oscillator.resize(oscRoot.clientWidth,oscRoot.clientHeight);
    const labels=window.SPX_TURNING?.points||[];
    const Fcount=matchToTurns(F.events,labels,fullDates,settings.compareDays);
    const Ccount=matchToTurns(C.events,labels,fullDates,settings.compareDays);
    const ftext=get("timing-fabian-status");
    if(ftext)ftext.textContent=
      "Fabian: "+F.completeWeeks+" completed trading weeks; "+F.events.length+
      " cross/trend-change signals. Latest completed week "+(F.lastCompletedWeek||"—")+
      "; SMA "+(F.lastMA?.toFixed(2)||"—")+
      ". Within ±"+settings.compareDays+" sessions of supplied turns: "+
      Fcount.matchedLows+"/"+Fcount.lows+" lows, "+Fcount.matchedHighs+
      "/"+Fcount.highs+" highs.";
    const ctext=get("timing-coppock-status");
    if(ctext)ctext.textContent=
      "Coppock: "+C.completedMonths+" completed months; "+C.events.length+
      " selected turning/crossover events. Last completed month "+
      (C.lastCompletedMonth||"—")+"; value "+
      (C.lastValue===null?"—":C.lastValue.toFixed(2))+
      ". Within ±"+settings.compareDays+" sessions of supplied turns: "+
      Ccount.matchedLows+"/"+Ccount.lows+" lows, "+Ccount.matchedHighs+
      "/"+Ccount.highs+" highs. Comparison is descriptive, not a forecast.";
    align();
    window.SPX_TIMING_LAST={fabian:F,coppock:C,settings};
  }
  for(const id of Object.values(ids)){
    const el=get(id);
    if(el)el.addEventListener(el.type==="checkbox"||el.tagName==="SELECT"?"change":"change",change);
  }
  get("timing-apply")?.addEventListener("click",change);
  get("timing-reset")?.addEventListener("click",()=>{
    settings=sanitize(defaults);putInputs();
    try{localStorage.setItem("spx-timing-attrs-v1",JSON.stringify(settings));}catch(_){}
    paint();
  });
  if(typeof ResizeObserver==="function")
    new ResizeObserver(()=>oscillator.resize(oscRoot.clientWidth,oscRoot.clientHeight)).observe(oscRoot);
  if(typeof MutationObserver==="function")
    new MutationObserver(()=>{
      const light=document.documentElement.dataset.theme==="light";
      oscillator.applyOptions({layout:{background:{type:"solid",color:light?"#fff":"#101a2a"},
        textColor:light?"#53677f":"#9aabc4",attributionLogo:true},
        grid:{vertLines:{color:light?"#edf2f7":"#223149"},
          horzLines:{color:light?"#edf2f7":"#223149"}}});
    }).observe(document.documentElement,{attributes:true,attributeFilter:["data-theme"]});
  putInputs();paint();
})();