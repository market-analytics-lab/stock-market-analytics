// Read only the pre-clipped data. Never execute the full discovery pipeline.
const fs=require("fs"),assert=require("assert/strict"),path=require("path")
const src=fs.readFileSync(path.join(__dirname,"../../../generate_spx_candle_report.cjs"),"utf8")
const daily=fs.readFileSync(0,"utf8").trim().split("\n").map(line=>{
 const [d,o,h,l,c]=line.split(",")
 assert(d<="2010-12-31")
 return {d,open:+o,high:+h,low:+l,close:+c}
}).filter(b=>b.d>="1962-01-02")
const up=i=>daily[i].close>daily[i].open,down=i=>daily[i].close<daily[i].open
assert(src.includes('def("Separated green candles G-R-G","sequence",i=>up(i)&&down(i-1)&&up(i-2))'))
let n=0,hits=0
for(let i=31;i<daily.length;i++){
 if(daily.slice(i-8,i+1).every(b=>b.high-b.low>.011)){
   n++;if(up(i)&&down(i-1)&&up(i-2))hits++
 }
}
assert.deepEqual([n,hits],[12165,1373])
console.log({n,hits})
