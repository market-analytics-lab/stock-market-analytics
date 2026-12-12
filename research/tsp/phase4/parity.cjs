// Reviewed math only. No archive scripts executed.
const fs=require("node:fs"),vm=require("node:vm");
const ctx=vm.createContext({window:{},document:{getElementById:()=>null}});
vm.runInContext(fs.readFileSync("spx-timing-indicators.js","utf8"),ctx);
const rows=JSON.parse(fs.readFileSync(0,"utf8"));
const run=w=>ctx.window.SPX_TIMING_MATH.fabian(rows,{fabianWeeks:w}).table;
console.log(JSON.stringify([35,39,43].map(run)));
