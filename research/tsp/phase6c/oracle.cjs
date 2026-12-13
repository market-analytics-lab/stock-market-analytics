// Expose only calculations from the frozen engine, without UI or retrospective ranking.
const fs=require("fs"),vm=require("vm");
const monthly=JSON.parse(fs.readFileSync(0,"utf8"));
const source=fs.readFileSync(__dirname+"/../../../spx-pattern-engine.js","utf8");
const ctx={window:{SPX_HISTORY:{monthly,lastCompleteMonth:monthly.at(-1)[0]},SPX_OHLC:{}}};
const core=source.split("  const trainLatest =")[0].replace('"1990-01-01"','"1930-01-01"');
vm.runInNewContext(core+'window.out={allFeatures,pivots,targets,predictionRows};})();',ctx);
process.stdout.write(JSON.stringify(ctx.window.out));
